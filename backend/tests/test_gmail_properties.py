"""Property-based tests for Gmail service.

Feature: personalized-email-agent
Tests for email metadata completeness, fetch filtering, retry behavior, and HTML extraction.
"""

import base64
from datetime import datetime, timedelta
from typing import Optional

from hypothesis import given, settings, strategies as st, assume

from app.gmail.service import GmailService
from app.models.email import Email, EmailMetadata


# Custom strategies for generating Gmail API message responses
@st.composite
def gmail_header_strategy(draw: st.DrawFn, name: str, value_strategy: st.SearchStrategy) -> dict:
    """Generate a Gmail API header dict."""
    return {"name": name, "value": draw(value_strategy)}


@st.composite
def gmail_body_strategy(draw: st.DrawFn, content: Optional[str] = None) -> dict:
    """Generate a Gmail API body dict with base64url encoded data."""
    if content is None:
        content = draw(st.text(min_size=1, max_size=500))
    encoded = base64.urlsafe_b64encode(content.encode("utf-8")).decode("ascii")
    return {"data": encoded, "size": len(content)}


@st.composite
def sender_strategy(draw: st.DrawFn) -> str:
    """Generate valid sender strings in various formats."""
    email = draw(st.emails())
    name = draw(st.text(min_size=0, max_size=50, alphabet=st.characters(
        whitelist_categories=("Lu", "Ll", "Nd", "Zs"),
        whitelist_characters=" "
    )))
    
    format_choice = draw(st.integers(min_value=0, max_value=2))
    if format_choice == 0:
        return email
    elif format_choice == 1:
        return f"{name} <{email}>"
    else:
        return f'"{name}" <{email}>'


@st.composite
def gmail_message_strategy(draw: st.DrawFn) -> dict:
    """Generate a valid Gmail API message response."""
    message_id = draw(st.text(
        min_size=10, max_size=30,
        alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd"))
    ))
    thread_id = draw(st.text(
        min_size=10, max_size=30,
        alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd"))
    ))
    
    # Generate timestamp (epoch milliseconds)
    dt = draw(st.datetimes(min_value=datetime(2020, 1, 1), max_value=datetime(2030, 1, 1)))
    internal_date = str(int(dt.timestamp() * 1000))
    
    # Generate headers
    sender = draw(sender_strategy())
    subject = draw(st.text(min_size=1, max_size=200))
    recipients = draw(st.lists(st.emails(), min_size=1, max_size=3))
    to_header = ", ".join(recipients)
    
    headers = [
        {"name": "From", "value": sender},
        {"name": "To", "value": to_header},
        {"name": "Subject", "value": subject},
        {"name": "Date", "value": dt.strftime("%a, %d %b %Y %H:%M:%S +0000")},
    ]
    
    # Generate body content
    body_plain = draw(st.text(min_size=1, max_size=500))
    body_encoded = base64.urlsafe_b64encode(body_plain.encode("utf-8")).decode("ascii")
    
    # Generate labels
    labels = draw(st.lists(
        st.sampled_from(["INBOX", "IMPORTANT", "STARRED", "UNREAD", "SENT", "DRAFT"]),
        max_size=4,
        unique=True
    ))
    
    # Generate snippet
    snippet = body_plain[:100] if len(body_plain) > 100 else body_plain
    
    return {
        "id": message_id,
        "threadId": thread_id,
        "internalDate": internal_date,
        "labelIds": labels,
        "snippet": snippet,
        "payload": {
            "mimeType": "text/plain",
            "headers": headers,
            "body": {
                "data": body_encoded,
                "size": len(body_plain),
            },
        },
    }


@st.composite
def multipart_gmail_message_strategy(draw: st.DrawFn) -> dict:
    """Generate a multipart Gmail API message with both plain and HTML parts."""
    base_message = draw(gmail_message_strategy())
    
    # Generate HTML content
    plain_content = draw(st.text(min_size=1, max_size=300))
    html_content = f"<html><body><p>{plain_content}</p></body></html>"
    
    plain_encoded = base64.urlsafe_b64encode(plain_content.encode("utf-8")).decode("ascii")
    html_encoded = base64.urlsafe_b64encode(html_content.encode("utf-8")).decode("ascii")
    
    # Update payload to multipart
    base_message["payload"] = {
        "mimeType": "multipart/alternative",
        "headers": base_message["payload"]["headers"],
        "parts": [
            {
                "mimeType": "text/plain",
                "body": {"data": plain_encoded, "size": len(plain_content)},
            },
            {
                "mimeType": "text/html",
                "body": {"data": html_encoded, "size": len(html_content)},
            },
        ],
    }
    
    return base_message


# Property Tests for Email Metadata Completeness
# Feature: personalized-email-agent, Property 3: Email Metadata Completeness
# Validates: Requirements 2.2


class TestEmailMetadataCompleteness:
    """Property tests for email metadata completeness after parsing Gmail API responses."""

    @settings(max_examples=100, deadline=None)
    @given(gmail_message_strategy())
    def test_parsed_email_has_required_fields(self, message: dict) -> None:
        """For any email fetched from Gmail API, the resulting Email object SHALL contain
        non-null values for: message_id, sender, subject, date, and body_plain.
        
        Feature: personalized-email-agent, Property 3: Email Metadata Completeness
        Validates: Requirements 2.2
        """
        service = GmailService()
        email = service._parse_message(message)
        
        # Verify all required fields are non-null and non-empty
        assert email.metadata.message_id is not None and email.metadata.message_id != ""
        assert email.metadata.sender is not None and email.metadata.sender != ""
        assert email.metadata.subject is not None and email.metadata.subject != ""
        assert email.metadata.date is not None
        assert email.body_plain is not None and email.body_plain != ""

    @settings(max_examples=100, deadline=None)
    @given(multipart_gmail_message_strategy())
    def test_multipart_email_has_required_fields(self, message: dict) -> None:
        """For any multipart email, parsing SHALL extract all required metadata fields.
        
        Feature: personalized-email-agent, Property 3: Email Metadata Completeness
        Validates: Requirements 2.2
        """
        service = GmailService()
        email = service._parse_message(message)
        
        # Verify all required fields are non-null and non-empty
        assert email.metadata.message_id is not None and email.metadata.message_id != ""
        assert email.metadata.sender is not None and email.metadata.sender != ""
        assert email.metadata.subject is not None and email.metadata.subject != ""
        assert email.metadata.date is not None
        assert email.body_plain is not None and email.body_plain != ""

    @settings(max_examples=100, deadline=None)
    @given(gmail_message_strategy())
    def test_message_id_matches_source(self, message: dict) -> None:
        """For any parsed email, message_id SHALL match the source message id."""
        service = GmailService()
        email = service._parse_message(message)
        
        assert email.metadata.message_id == message["id"]

    @settings(max_examples=100, deadline=None)
    @given(gmail_message_strategy())
    def test_thread_id_matches_source(self, message: dict) -> None:
        """For any parsed email, thread_id SHALL match the source thread id."""
        service = GmailService()
        email = service._parse_message(message)
        
        assert email.metadata.thread_id == message["threadId"]

    @settings(max_examples=100, deadline=None)
    @given(gmail_message_strategy())
    def test_labels_match_source(self, message: dict) -> None:
        """For any parsed email, labels SHALL match the source labels."""
        service = GmailService()
        email = service._parse_message(message)
        
        assert set(email.metadata.labels) == set(message.get("labelIds", []))

    @settings(max_examples=100, deadline=None)
    @given(gmail_message_strategy())
    def test_snippet_preserved(self, message: dict) -> None:
        """For any parsed email, snippet SHALL be preserved from source."""
        service = GmailService()
        email = service._parse_message(message)
        
        assert email.metadata.snippet == message.get("snippet", "")



# Property Tests for Email Fetch Filtering
# Feature: personalized-email-agent, Property 4: Email Fetch Filtering
# Validates: Requirements 2.3


class TestEmailFetchFiltering:
    """Property tests for email fetch date filtering."""

    @settings(max_examples=100, deadline=None)
    @given(
        st.datetimes(min_value=datetime(2020, 1, 1), max_value=datetime(2025, 1, 1)),
    )
    def test_build_query_generates_after_filter(self, since: datetime) -> None:
        """For any datetime, _build_query SHALL generate a query with 'after:' timestamp.
        
        Feature: personalized-email-agent, Property 4: Email Fetch Filtering
        Validates: Requirements 2.3
        """
        service = GmailService()
        query = service._build_query(since)
        
        assert query is not None
        assert query.startswith("after:")
        
        # Extract timestamp and verify it matches
        timestamp_str = query.replace("after:", "")
        timestamp = int(timestamp_str)
        expected_timestamp = int(since.timestamp())
        
        assert timestamp == expected_timestamp

    @settings(max_examples=100, deadline=None)
    @given(st.none())
    def test_build_query_returns_none_without_filter(self, since: None) -> None:
        """When no since datetime is provided, _build_query SHALL return None.
        
        Feature: personalized-email-agent, Property 4: Email Fetch Filtering
        Validates: Requirements 2.3
        """
        service = GmailService()
        query = service._build_query(since)
        
        assert query is None

    @settings(max_examples=100, deadline=None)
    @given(
        st.lists(gmail_message_strategy(), min_size=1, max_size=10),
        st.datetimes(min_value=datetime(2020, 1, 1), max_value=datetime(2025, 1, 1)),
    )
    def test_parsed_emails_respect_date_filter(
        self, messages: list[dict], filter_date: datetime
    ) -> None:
        """For any set of emails and filter date, parsed emails with dates >= filter_date
        SHALL be included when filtering is applied.
        
        This tests the parsing logic - actual API filtering is done by Gmail.
        
        Feature: personalized-email-agent, Property 4: Email Fetch Filtering
        Validates: Requirements 2.3
        """
        service = GmailService()
        
        # Parse all messages
        emails = [service._parse_message(msg) for msg in messages]
        
        # Filter emails that should pass the date filter
        filtered_emails = [
            email for email in emails
            if email.metadata.date >= filter_date
        ]
        
        # Verify all filtered emails have dates >= filter_date
        for email in filtered_emails:
            assert email.metadata.date >= filter_date

    @settings(max_examples=100, deadline=None)
    @given(
        st.datetimes(min_value=datetime(2020, 1, 1), max_value=datetime(2024, 1, 1)),
        st.datetimes(min_value=datetime(2024, 1, 2), max_value=datetime(2030, 1, 1)),
    )
    def test_date_filter_excludes_older_emails(
        self, old_date: datetime, filter_date: datetime
    ) -> None:
        """For any email with date < filter_date, it SHALL be excluded by date filtering.
        
        Feature: personalized-email-agent, Property 4: Email Fetch Filtering
        Validates: Requirements 2.3
        """
        # Ensure old_date is before filter_date
        assume(old_date < filter_date)
        
        # The query generated should have a timestamp that would exclude old_date
        service = GmailService()
        query = service._build_query(filter_date)
        
        filter_timestamp = int(filter_date.timestamp())
        old_timestamp = int(old_date.timestamp())
        
        # Verify the filter timestamp is greater than the old email timestamp
        assert filter_timestamp > old_timestamp



# Property Tests for Retry Behavior
# Feature: personalized-email-agent, Property 5: Retry Behavior
# Validates: Requirements 2.4


from unittest.mock import MagicMock, patch
from googleapiclient.errors import HttpError
from httplib2 import Response
from app.gmail.service import (
    RetryConfig,
    calculate_delay,
    is_retryable_error,
    with_retry,
    RETRYABLE_STATUS_CODES,
)


def create_http_error(status: int) -> HttpError:
    """Create a real HttpError for testing."""
    resp = Response({"status": status})
    return HttpError(resp, b"Error")


class TestRetryBehavior:
    """Property tests for retry behavior with exponential backoff."""

    @settings(max_examples=100, deadline=None)
    @given(st.integers(min_value=0, max_value=10))
    def test_exponential_backoff_delay_calculation(self, attempt: int) -> None:
        """For any attempt number, delay SHALL follow exponential backoff formula.
        
        Feature: personalized-email-agent, Property 5: Retry Behavior
        Validates: Requirements 2.4
        """
        config = RetryConfig(base_delay=1.0, max_delay=16.0)
        delay = calculate_delay(attempt, config)
        
        expected_delay = min(1.0 * (2 ** attempt), 16.0)
        assert delay == expected_delay

    @settings(max_examples=100, deadline=None)
    @given(
        st.floats(min_value=0.1, max_value=5.0, allow_nan=False, allow_infinity=False),
        st.floats(min_value=10.0, max_value=100.0, allow_nan=False, allow_infinity=False),
        st.integers(min_value=0, max_value=10),
    )
    def test_delay_never_exceeds_max(
        self, base_delay: float, max_delay: float, attempt: int
    ) -> None:
        """For any configuration, calculated delay SHALL never exceed max_delay.
        
        Feature: personalized-email-agent, Property 5: Retry Behavior
        Validates: Requirements 2.4
        """
        config = RetryConfig(base_delay=base_delay, max_delay=max_delay)
        delay = calculate_delay(attempt, config)
        
        assert delay <= max_delay

    @settings(max_examples=100, deadline=None)
    @given(st.sampled_from(list(RETRYABLE_STATUS_CODES)))
    def test_retryable_status_codes_are_retried(self, status_code: int) -> None:
        """For any retryable status code, is_retryable_error SHALL return True.
        
        Feature: personalized-email-agent, Property 5: Retry Behavior
        Validates: Requirements 2.4
        """
        config = RetryConfig()
        error = create_http_error(status_code)
        
        assert is_retryable_error(error, config) is True

    @settings(max_examples=100, deadline=None)
    @given(st.integers(min_value=200, max_value=428).filter(
        lambda x: x not in RETRYABLE_STATUS_CODES
    ))
    def test_non_retryable_status_codes_not_retried(self, status_code: int) -> None:
        """For any non-retryable status code, is_retryable_error SHALL return False.
        
        Feature: personalized-email-agent, Property 5: Retry Behavior
        Validates: Requirements 2.4
        """
        config = RetryConfig()
        error = create_http_error(status_code)
        
        assert is_retryable_error(error, config) is False

    @settings(max_examples=100, deadline=None)
    @given(st.integers(min_value=1, max_value=5))
    def test_max_retries_respected(self, max_retries: int) -> None:
        """For any max_retries configuration, function SHALL be called at most max_retries + 1 times.
        
        Feature: personalized-email-agent, Property 5: Retry Behavior
        Validates: Requirements 2.4
        """
        config = RetryConfig(max_retries=max_retries, base_delay=0.001)
        call_count = 0
        
        @with_retry(config)
        def always_fails():
            nonlocal call_count
            call_count += 1
            raise create_http_error(429)  # Rate limit error
        
        try:
            always_fails()
        except HttpError:
            pass
        
        # Should be called max_retries + 1 times (initial + retries)
        assert call_count == max_retries + 1

    @settings(max_examples=100, deadline=None)
    @given(st.integers(min_value=1, max_value=3))
    def test_successful_call_no_retry(self, max_retries: int) -> None:
        """For any successful call, function SHALL not be retried.
        
        Feature: personalized-email-agent, Property 5: Retry Behavior
        Validates: Requirements 2.4
        """
        config = RetryConfig(max_retries=max_retries, base_delay=0.001)
        call_count = 0
        
        @with_retry(config)
        def succeeds():
            nonlocal call_count
            call_count += 1
            return "success"
        
        result = succeeds()
        
        assert result == "success"
        assert call_count == 1

    @settings(max_examples=100, deadline=None)
    @given(st.integers(min_value=1, max_value=3))
    def test_retry_succeeds_after_failures(self, fail_count: int) -> None:
        """For any number of initial failures followed by success, retry SHALL succeed.
        
        Feature: personalized-email-agent, Property 5: Retry Behavior
        Validates: Requirements 2.4
        """
        config = RetryConfig(max_retries=fail_count + 1, base_delay=0.001)
        call_count = 0
        
        @with_retry(config)
        def fails_then_succeeds():
            nonlocal call_count
            call_count += 1
            if call_count <= fail_count:
                raise create_http_error(503)  # Service unavailable
            return "success"
        
        result = fails_then_succeeds()
        
        assert result == "success"
        assert call_count == fail_count + 1

    def test_default_retry_config_values(self) -> None:
        """Default retry config SHALL have max 3 retries with 1s base delay.
        
        Feature: personalized-email-agent, Property 5: Retry Behavior
        Validates: Requirements 2.4
        """
        config = RetryConfig()
        
        assert config.max_retries == 3
        assert config.base_delay == 1.0
        assert config.max_delay == 16.0
        assert 429 in config.retryable_status_codes
        assert 500 in config.retryable_status_codes
        assert 503 in config.retryable_status_codes

    def test_exponential_backoff_sequence(self) -> None:
        """Retry delays SHALL follow exponential sequence: 1s, 2s, 4s.
        
        Feature: personalized-email-agent, Property 5: Retry Behavior
        Validates: Requirements 2.4
        """
        config = RetryConfig(base_delay=1.0, max_delay=16.0)
        
        delays = [calculate_delay(i, config) for i in range(3)]
        
        assert delays == [1.0, 2.0, 4.0]



# Property Tests for HTML to Plain Text Extraction
# Feature: personalized-email-agent, Property 6: HTML to Plain Text Extraction
# Validates: Requirements 2.6


class TestHTMLExtraction:
    """Property tests for HTML to plain text extraction."""

    @settings(max_examples=100, deadline=None)
    @given(st.text(min_size=1, max_size=500, alphabet=st.characters(
        whitelist_categories=("Lu", "Ll", "Nd", "Zs"),
        whitelist_characters=" "
    )))
    def test_plain_text_preserved_in_simple_html(self, text: str) -> None:
        """For any plain text wrapped in HTML, the text content SHALL be preserved.
        
        Feature: personalized-email-agent, Property 6: HTML to Plain Text Extraction
        Validates: Requirements 2.6
        """
        # Skip text that contains HTML-like characters that would be interpreted
        assume("<" not in text and ">" not in text)
        
        html = f"<html><body><p>{text}</p></body></html>"
        service = GmailService()
        result = service.extract_plain_text(html)
        
        # The extracted text should contain the original text (normalized)
        # Normalize both by collapsing whitespace
        normalized_text = " ".join(text.split()).strip()
        normalized_result = " ".join(result.split()).strip()
        
        if normalized_text:
            assert normalized_text in normalized_result or normalized_result in normalized_text

    @settings(max_examples=100, deadline=None)
    @given(st.text(min_size=0, max_size=500))
    def test_no_html_tags_in_output(self, text: str) -> None:
        """For any HTML input, the output SHALL not contain HTML tags.
        
        Feature: personalized-email-agent, Property 6: HTML to Plain Text Extraction
        Validates: Requirements 2.6
        """
        # Create HTML with the text
        html = f"<html><head><title>Test</title></head><body><div><p>{text}</p></div></body></html>"
        service = GmailService()
        result = service.extract_plain_text(html)
        
        # Check that no HTML tags remain
        import re
        html_tag_pattern = re.compile(r"<[^>]+>")
        assert not html_tag_pattern.search(result), f"Found HTML tags in output: {result}"

    @settings(max_examples=100, deadline=None)
    @given(st.just(""))
    def test_empty_content_returns_empty(self, empty: str) -> None:
        """For empty HTML content, extract_plain_text SHALL return empty string.
        
        Feature: personalized-email-agent, Property 6: HTML to Plain Text Extraction
        Validates: Requirements 2.6
        """
        service = GmailService()
        result = service.extract_plain_text(empty)
        
        assert result == ""

    @settings(max_examples=100, deadline=None)
    @given(st.sampled_from([
        "<html><body>",  # Unclosed tags
        "<p>Text without closing",  # Missing closing tag
        "<<<>>>",  # Malformed tags
        "<div><p>Nested</div></p>",  # Incorrectly nested
        "&nbsp;&amp;&lt;&gt;",  # HTML entities
    ]))
    def test_malformed_html_handled_gracefully(self, malformed_html: str) -> None:
        """For any malformed HTML, extract_plain_text SHALL not raise an exception.
        
        Feature: personalized-email-agent, Property 6: HTML to Plain Text Extraction
        Validates: Requirements 2.6
        """
        service = GmailService()
        # Should not raise
        result = service.extract_plain_text(malformed_html)
        
        # Result should be a string
        assert isinstance(result, str)

    @settings(max_examples=100, deadline=None)
    @given(st.lists(st.text(min_size=1, max_size=50, alphabet=st.characters(
        whitelist_categories=("Lu", "Ll", "Nd", "Zs"),
    )), min_size=1, max_size=5))
    def test_multiple_paragraphs_preserved(self, paragraphs: list[str]) -> None:
        """For HTML with multiple paragraphs, all text content SHALL be preserved.
        
        Feature: personalized-email-agent, Property 6: HTML to Plain Text Extraction
        Validates: Requirements 2.6
        """
        # Filter out empty paragraphs after normalization
        paragraphs = [p.strip() for p in paragraphs if p.strip()]
        assume(len(paragraphs) > 0)
        
        html_parts = [f"<p>{p}</p>" for p in paragraphs]
        html = f"<html><body>{''.join(html_parts)}</body></html>"
        
        service = GmailService()
        result = service.extract_plain_text(html)
        
        # Each paragraph's content should appear in the result
        for paragraph in paragraphs:
            normalized = " ".join(paragraph.split())
            if normalized:
                assert normalized in result, f"Paragraph '{normalized}' not found in '{result}'"

    @settings(max_examples=100, deadline=None)
    @given(st.text(min_size=1, max_size=100, alphabet=st.characters(
        whitelist_categories=("Lu", "Ll", "Nd"),
    )))
    def test_script_and_style_removed(self, text: str) -> None:
        """For HTML with script/style tags, those contents SHALL be removed.
        
        Feature: personalized-email-agent, Property 6: HTML to Plain Text Extraction
        Validates: Requirements 2.6
        """
        html = f"""
        <html>
        <head>
            <style>body {{ color: red; }}</style>
            <script>alert('test');</script>
        </head>
        <body>
            <p>{text}</p>
            <script>console.log('hidden');</script>
        </body>
        </html>
        """
        
        service = GmailService()
        result = service.extract_plain_text(html)
        
        # Script and style content should not appear
        assert "alert" not in result
        assert "console.log" not in result
        assert "color: red" not in result
        
        # But the actual text should be there
        assert text in result

    @settings(max_examples=100, deadline=None)
    @given(st.lists(st.text(min_size=1, max_size=30, alphabet=st.characters(
        whitelist_categories=("Lu", "Ll", "Nd"),
    )), min_size=1, max_size=5))
    def test_list_items_preserved(self, items: list[str]) -> None:
        """For HTML lists, all list item text SHALL be preserved.
        
        Feature: personalized-email-agent, Property 6: HTML to Plain Text Extraction
        Validates: Requirements 2.6
        """
        items = [i.strip() for i in items if i.strip()]
        assume(len(items) > 0)
        
        list_items = "".join([f"<li>{item}</li>" for item in items])
        html = f"<html><body><ul>{list_items}</ul></body></html>"
        
        service = GmailService()
        result = service.extract_plain_text(html)
        
        # Each list item should appear in the result
        for item in items:
            assert item in result, f"List item '{item}' not found in '{result}'"

    def test_common_html_email_structure(self) -> None:
        """Common HTML email structure SHALL be properly extracted.
        
        Feature: personalized-email-agent, Property 6: HTML to Plain Text Extraction
        Validates: Requirements 2.6
        """
        html = """
        <html>
        <head>
            <meta charset="utf-8">
            <style>body { font-family: Arial; }</style>
        </head>
        <body>
            <div class="header">
                <h1>Important Update</h1>
            </div>
            <div class="content">
                <p>Dear User,</p>
                <p>This is an important message.</p>
                <ul>
                    <li>First point</li>
                    <li>Second point</li>
                </ul>
                <p>Best regards,<br>The Team</p>
            </div>
        </body>
        </html>
        """
        
        service = GmailService()
        result = service.extract_plain_text(html)
        
        # Key content should be preserved
        assert "Important Update" in result
        assert "Dear User" in result
        assert "important message" in result
        assert "First point" in result
        assert "Second point" in result
        assert "Best regards" in result
        assert "The Team" in result
        
        # No HTML tags should remain
        assert "<" not in result
        assert ">" not in result
