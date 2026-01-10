"""Gmail API integration service for fetching and processing emails."""

import base64
import functools
import logging
import time
from datetime import datetime
from typing import Callable, Optional, TypeVar

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from app.models.email import Email, EmailMetadata

logger = logging.getLogger(__name__)

# Type variable for generic return type
T = TypeVar("T")

# HTTP status codes that are retryable
RETRYABLE_STATUS_CODES = {
    429,  # Too Many Requests (rate limiting)
    500,  # Internal Server Error
    502,  # Bad Gateway
    503,  # Service Unavailable
    504,  # Gateway Timeout
}

# Default retry configuration
DEFAULT_MAX_RETRIES = 3
DEFAULT_BASE_DELAY = 1.0  # seconds
DEFAULT_MAX_DELAY = 16.0  # seconds


class RetryConfig:
    """Configuration for retry behavior."""

    def __init__(
        self,
        max_retries: int = DEFAULT_MAX_RETRIES,
        base_delay: float = DEFAULT_BASE_DELAY,
        max_delay: float = DEFAULT_MAX_DELAY,
        retryable_status_codes: Optional[set[int]] = None,
    ):
        """Initialize retry configuration.

        Args:
            max_retries: Maximum number of retry attempts.
            base_delay: Base delay in seconds for exponential backoff.
            max_delay: Maximum delay in seconds between retries.
            retryable_status_codes: Set of HTTP status codes to retry on.
        """
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.retryable_status_codes = retryable_status_codes or RETRYABLE_STATUS_CODES


def is_retryable_error(error: Exception, config: RetryConfig) -> bool:
    """Check if an error is retryable.

    Args:
        error: The exception to check.
        config: Retry configuration.

    Returns:
        True if the error is retryable, False otherwise.
    """
    if isinstance(error, HttpError):
        return error.resp.status in config.retryable_status_codes
    # Also retry on connection errors
    if isinstance(error, (ConnectionError, TimeoutError)):
        return True
    return False


def calculate_delay(attempt: int, config: RetryConfig) -> float:
    """Calculate delay for exponential backoff.

    Args:
        attempt: Current attempt number (0-indexed).
        config: Retry configuration.

    Returns:
        Delay in seconds.
    """
    # Exponential backoff: base_delay * 2^attempt
    delay = config.base_delay * (2 ** attempt)
    return min(delay, config.max_delay)


def with_retry(
    config: Optional[RetryConfig] = None,
) -> Callable[[Callable[..., T]], Callable[..., T]]:
    """Decorator for adding retry logic with exponential backoff.

    Args:
        config: Optional retry configuration. Uses defaults if not provided.

    Returns:
        Decorated function with retry logic.
    """
    if config is None:
        config = RetryConfig()

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> T:
            last_error: Optional[Exception] = None

            for attempt in range(config.max_retries + 1):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_error = e

                    if not is_retryable_error(e, config):
                        logger.warning(
                            f"Non-retryable error in {func.__name__}: {e}"
                        )
                        raise

                    if attempt < config.max_retries:
                        delay = calculate_delay(attempt, config)
                        logger.info(
                            f"Retryable error in {func.__name__} (attempt {attempt + 1}/"
                            f"{config.max_retries + 1}): {e}. Retrying in {delay:.1f}s..."
                        )
                        time.sleep(delay)
                    else:
                        logger.error(
                            f"Max retries ({config.max_retries}) exceeded for "
                            f"{func.__name__}: {e}"
                        )

            # Should not reach here, but raise last error if we do
            if last_error:
                raise last_error
            raise RuntimeError(f"Unexpected state in retry logic for {func.__name__}")

        return wrapper

    return decorator


def retry_gmail_api(func: Callable[..., T]) -> Callable[..., T]:
    """Convenience decorator for Gmail API calls with default retry config.

    Configures:
    - Max 3 retries
    - Exponential backoff: 1s, 2s, 4s delays
    - Retries on rate limiting (429) and transient server errors (5xx)

    Args:
        func: Function to wrap with retry logic.

    Returns:
        Wrapped function with retry logic.
    """
    config = RetryConfig(
        max_retries=3,
        base_delay=1.0,
        max_delay=16.0,
    )
    return with_retry(config)(func)


class GmailService:
    """Service for interacting with Gmail API to fetch and process emails."""

    GMAIL_API_VERSION = "v1"
    GMAIL_API_SERVICE = "gmail"

    def __init__(self, credentials: Optional[Credentials] = None):
        """Initialize GmailService.

        Args:
            credentials: Google OAuth credentials for Gmail API access.
        """
        self._credentials = credentials
        self._service = None

    def _get_service(self):
        """Get or create Gmail API service instance.

        Returns:
            Gmail API service resource.

        Raises:
            ValueError: If credentials are not set.
        """
        if self._credentials is None:
            raise ValueError("Gmail credentials not set. Call set_credentials first.")

        if self._service is None:
            self._service = build(
                self.GMAIL_API_SERVICE,
                self.GMAIL_API_VERSION,
                credentials=self._credentials,
            )
        return self._service

    def set_credentials(self, credentials: Credentials) -> None:
        """Set or update Gmail API credentials.

        Args:
            credentials: Google OAuth credentials.
        """
        self._credentials = credentials
        self._service = None  # Reset service to use new credentials

    @staticmethod
    def create_credentials_from_token(
        access_token: str,
        refresh_token: Optional[str] = None,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
    ) -> Credentials:
        """Create Google credentials from OAuth tokens.

        Args:
            access_token: Gmail access token.
            refresh_token: Optional refresh token.
            client_id: Optional Google client ID for refresh.
            client_secret: Optional Google client secret for refresh.

        Returns:
            Google OAuth Credentials object.
        """
        return Credentials(
            token=access_token,
            refresh_token=refresh_token,
            token_uri="https://oauth2.googleapis.com/token",
            client_id=client_id,
            client_secret=client_secret,
        )

    def fetch_emails(
        self,
        since: Optional[datetime] = None,
        max_results: int = 100,
        label_ids: Optional[list[str]] = None,
    ) -> list[Email]:
        """Fetch emails from Gmail API with optional date filtering.

        Args:
            since: Only fetch emails received after this datetime.
            max_results: Maximum number of emails to fetch (default 100).
            label_ids: Optional list of label IDs to filter by.

        Returns:
            List of Email objects with metadata and content.

        Raises:
            ValueError: If credentials are not set.
            HttpError: If Gmail API request fails after retries.
        """
        service = self._get_service()

        # Build query string for date filtering
        query = self._build_query(since)

        # List messages with retry logic
        messages_response = self._list_messages_with_retry(
            service, query, max_results, label_ids
        )

        messages = messages_response.get("messages", [])
        emails = []

        for msg_info in messages:
            try:
                email = self.get_email_by_id(msg_info["id"])
                emails.append(email)
            except HttpError as e:
                logger.warning(f"Failed to fetch email {msg_info['id']}: {e}")
                continue

        return emails

    @retry_gmail_api
    def _list_messages_with_retry(
        self,
        service,
        query: Optional[str],
        max_results: int,
        label_ids: Optional[list[str]],
    ) -> dict:
        """List messages with retry logic.

        Args:
            service: Gmail API service.
            query: Search query string.
            max_results: Maximum results to return.
            label_ids: Label IDs to filter by.

        Returns:
            API response dict with messages.
        """
        return (
            service.users()
            .messages()
            .list(
                userId="me",
                maxResults=max_results,
                q=query if query else None,
                labelIds=label_ids,
            )
            .execute()
        )

    def get_email_by_id(self, message_id: str) -> Email:
        """Fetch a specific email by its message ID.

        Args:
            message_id: Gmail message ID.

        Returns:
            Email object with full content.

        Raises:
            ValueError: If credentials are not set.
            HttpError: If Gmail API request fails after retries.
        """
        service = self._get_service()
        message = self._get_message_with_retry(service, message_id)
        return self._parse_message(message)

    @retry_gmail_api
    def _get_message_with_retry(self, service, message_id: str) -> dict:
        """Get a single message with retry logic.

        Args:
            service: Gmail API service.
            message_id: Message ID to fetch.

        Returns:
            Raw message dict from Gmail API.
        """
        return (
            service.users()
            .messages()
            .get(userId="me", id=message_id, format="full")
            .execute()
        )

    def _build_query(self, since: Optional[datetime] = None) -> Optional[str]:
        """Build Gmail search query string.

        Args:
            since: Optional datetime to filter emails after.

        Returns:
            Query string or None if no filters.
        """
        if since is None:
            return None

        # Gmail API uses Unix timestamp in seconds for precise date filtering
        timestamp = int(since.timestamp())
        return f"after:{timestamp}"

    def _parse_message(self, message: dict) -> Email:
        """Parse Gmail API message response into Email model.

        Args:
            message: Raw message dict from Gmail API.

        Returns:
            Email object with parsed content.
        """
        payload = message.get("payload", {})
        headers = payload.get("headers", [])

        # Extract headers
        header_dict = {h["name"].lower(): h["value"] for h in headers}

        # Parse sender
        sender_full = header_dict.get("from", "")
        sender, sender_name = self._parse_sender(sender_full)

        # Parse recipients
        recipients = self._parse_recipients(header_dict.get("to", ""))

        # Parse date
        date = self._parse_date(
            header_dict.get("date", ""),
            message.get("internalDate"),
        )

        # Extract body content
        body_plain, body_html = self._extract_body(payload)

        # Check for attachments
        attachments = self._extract_attachments(payload)

        metadata = EmailMetadata(
            message_id=message["id"],
            thread_id=message.get("threadId", message["id"]),
            sender=sender,
            sender_name=sender_name,
            recipients=recipients,
            subject=header_dict.get("subject", "(No Subject)"),
            date=date,
            labels=message.get("labelIds", []),
            snippet=message.get("snippet", ""),
            has_attachments=len(attachments) > 0,
        )

        return Email(
            metadata=metadata,
            body_plain=body_plain,
            body_html=body_html if body_html else None,
            attachments=attachments,
        )

    def _parse_sender(self, sender_full: str) -> tuple[str, str]:
        """Parse sender string into email and display name.

        Args:
            sender_full: Full sender string (e.g., "John Doe <john@example.com>").

        Returns:
            Tuple of (email_address, display_name).
        """
        if not sender_full:
            return "", ""

        # Handle format: "Display Name <email@example.com>"
        if "<" in sender_full and ">" in sender_full:
            name_part = sender_full.split("<")[0].strip().strip('"')
            email_part = sender_full.split("<")[1].split(">")[0].strip()
            return email_part, name_part

        # Plain email address
        return sender_full.strip(), ""

    def _parse_recipients(self, to_header: str) -> list[str]:
        """Parse recipients from To header.

        Args:
            to_header: To header value.

        Returns:
            List of recipient email addresses.
        """
        if not to_header:
            return []

        recipients = []
        for recipient in to_header.split(","):
            recipient = recipient.strip()
            if "<" in recipient and ">" in recipient:
                email = recipient.split("<")[1].split(">")[0].strip()
                recipients.append(email)
            elif recipient:
                recipients.append(recipient)

        return recipients

    def _parse_date(
        self, date_header: str, internal_date: Optional[str]
    ) -> datetime:
        """Parse email date from headers or internal date.

        Args:
            date_header: Date header value.
            internal_date: Gmail internal date (epoch milliseconds).

        Returns:
            Parsed datetime object.
        """
        # Try internal date first (more reliable)
        if internal_date:
            try:
                timestamp_ms = int(internal_date)
                return datetime.fromtimestamp(timestamp_ms / 1000)
            except (ValueError, TypeError):
                pass

        # Try parsing date header
        if date_header:
            from email.utils import parsedate_to_datetime

            try:
                return parsedate_to_datetime(date_header)
            except (ValueError, TypeError):
                pass

        # Fallback to current time
        return datetime.utcnow()

    def _extract_body(self, payload: dict) -> tuple[str, Optional[str]]:
        """Extract plain text and HTML body from message payload.

        Args:
            payload: Message payload dict.

        Returns:
            Tuple of (plain_text_body, html_body).
        """
        body_plain = ""
        body_html = None

        mime_type = payload.get("mimeType", "")

        # Simple message with body directly in payload
        if mime_type == "text/plain":
            body_plain = self._decode_body(payload.get("body", {}))
        elif mime_type == "text/html":
            body_html = self._decode_body(payload.get("body", {}))

        # Multipart message - recursively extract parts
        parts = payload.get("parts", [])
        if parts:
            body_plain, body_html = self._extract_body_from_parts(parts)

        return body_plain, body_html

    def _extract_body_from_parts(
        self, parts: list[dict]
    ) -> tuple[str, Optional[str]]:
        """Recursively extract body content from message parts.

        Args:
            parts: List of message part dicts.

        Returns:
            Tuple of (plain_text_body, html_body).
        """
        body_plain = ""
        body_html = None

        for part in parts:
            mime_type = part.get("mimeType", "")

            if mime_type == "text/plain" and not body_plain:
                body_plain = self._decode_body(part.get("body", {}))
            elif mime_type == "text/html" and body_html is None:
                body_html = self._decode_body(part.get("body", {}))
            elif mime_type.startswith("multipart/"):
                # Recursively process nested parts
                nested_parts = part.get("parts", [])
                if nested_parts:
                    nested_plain, nested_html = self._extract_body_from_parts(
                        nested_parts
                    )
                    if not body_plain and nested_plain:
                        body_plain = nested_plain
                    if body_html is None and nested_html:
                        body_html = nested_html

        return body_plain, body_html

    def _decode_body(self, body: dict) -> str:
        """Decode base64url encoded body data.

        Args:
            body: Body dict with 'data' field.

        Returns:
            Decoded string content.
        """
        data = body.get("data", "")
        if not data:
            return ""

        try:
            # Gmail uses URL-safe base64 encoding
            decoded = base64.urlsafe_b64decode(data)
            return decoded.decode("utf-8", errors="replace")
        except Exception as e:
            logger.warning(f"Failed to decode body: {e}")
            return ""

    def _extract_attachments(self, payload: dict) -> list[dict[str, str]]:
        """Extract attachment information from message payload.

        Args:
            payload: Message payload dict.

        Returns:
            List of attachment info dicts with filename and mimeType.
        """
        attachments = []
        self._collect_attachments(payload, attachments)
        return attachments

    def _collect_attachments(
        self, part: dict, attachments: list[dict[str, str]]
    ) -> None:
        """Recursively collect attachment info from message parts.

        Args:
            part: Message part dict.
            attachments: List to append attachment info to.
        """
        filename = part.get("filename", "")
        body = part.get("body", {})

        # Check if this part is an attachment
        if filename and body.get("attachmentId"):
            attachments.append(
                {
                    "filename": filename,
                    "mimeType": part.get("mimeType", "application/octet-stream"),
                    "attachmentId": body.get("attachmentId", ""),
                    "size": str(body.get("size", 0)),
                }
            )

        # Recursively check nested parts
        for nested_part in part.get("parts", []):
            self._collect_attachments(nested_part, attachments)

    @staticmethod
    def extract_plain_text(html_content: str) -> str:
        """Extract plain text from HTML email body.

        Preserves text structure while removing HTML tags. Handles edge cases
        like empty content and malformed HTML gracefully.

        Args:
            html_content: HTML string to extract text from.

        Returns:
            Plain text content with preserved structure.
        """
        if not html_content:
            return ""

        try:
            from bs4 import BeautifulSoup

            # Parse HTML with html.parser (built-in, handles malformed HTML)
            soup = BeautifulSoup(html_content, "html.parser")

            # Remove script and style elements
            for element in soup(["script", "style", "head", "meta", "link"]):
                element.decompose()

            # Handle common block elements to preserve structure
            # Add newlines before/after block elements
            block_elements = [
                "p", "div", "br", "h1", "h2", "h3", "h4", "h5", "h6",
                "li", "tr", "td", "th", "blockquote", "pre", "hr",
            ]

            for tag in soup.find_all(block_elements):
                # Add newline before block element
                if tag.string:
                    tag.string.replace_with(f"\n{tag.string}\n")
                else:
                    # For tags with nested content, add markers
                    tag.insert_before("\n")
                    tag.insert_after("\n")

            # Handle list items specially
            for li in soup.find_all("li"):
                li.insert_before("• ")

            # Get text content
            text = soup.get_text(separator=" ")

            # Clean up whitespace
            lines = []
            for line in text.split("\n"):
                # Strip each line and skip empty lines
                stripped = line.strip()
                if stripped:
                    # Normalize internal whitespace
                    cleaned = " ".join(stripped.split())
                    lines.append(cleaned)

            # Join with single newlines, then collapse multiple newlines
            result = "\n".join(lines)

            # Collapse multiple consecutive newlines to max 2
            while "\n\n\n" in result:
                result = result.replace("\n\n\n", "\n\n")

            return result.strip()

        except Exception as e:
            logger.warning(f"Failed to extract plain text from HTML: {e}")
            # Fallback: return raw content with tags stripped using regex
            import re
            # Remove HTML tags
            text = re.sub(r"<[^>]+>", " ", html_content)
            # Normalize whitespace
            text = " ".join(text.split())
            return text.strip()
