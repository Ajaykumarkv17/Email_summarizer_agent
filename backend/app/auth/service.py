"""Authentication service for Google OAuth and Cognito session management."""

import secrets
from datetime import datetime, timedelta
from typing import Optional
from urllib.parse import urlencode

import boto3
from botocore.exceptions import ClientError

from app.config import settings
from app.models.auth import AuthTokens, TokenValidationResult, UserSession


# Gmail read-only scope required for email access
GMAIL_READONLY_SCOPE = "https://www.googleapis.com/auth/gmail.readonly"

# Google OAuth endpoints
GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_URL = "https://www.googleapis.com/oauth2/v2/userinfo"

# Required OAuth scopes
OAUTH_SCOPES = [
    GMAIL_READONLY_SCOPE,
    "openid",
    "email",
    "profile",
]


class AuthService:
    """Handles Google OAuth authentication and Cognito session management."""

    def __init__(
        self,
        cognito_client: Optional[boto3.client] = None,
        user_pool_id: Optional[str] = None,
        client_id: Optional[str] = None,
        google_client_id: Optional[str] = None,
        google_client_secret: Optional[str] = None,
        google_redirect_uri: Optional[str] = None,
    ):
        """Initialize AuthService with configuration.

        Args:
            cognito_client: Boto3 Cognito Identity Provider client
            user_pool_id: Cognito User Pool ID
            client_id: Cognito App Client ID
            google_client_id: Google OAuth Client ID
            google_client_secret: Google OAuth Client Secret
            google_redirect_uri: OAuth callback redirect URI
        """
        self.cognito = cognito_client or boto3.client(
            "cognito-idp", region_name=settings.aws_region
        )
        self.user_pool_id = user_pool_id or settings.cognito_user_pool_id
        self.client_id = client_id or settings.cognito_client_id
        self.google_client_id = google_client_id or settings.google_client_id
        self.google_client_secret = google_client_secret or settings.google_client_secret
        self.google_redirect_uri = google_redirect_uri or settings.google_redirect_uri

    def generate_oauth_url(self, state: Optional[str] = None) -> str:
        """Generate Google OAuth authorization URL.

        Args:
            state: Optional state parameter for CSRF protection.
                   If not provided, a random state will be generated.

        Returns:
            The full Google OAuth authorization URL with required parameters.
        """
        if state is None:
            state = secrets.token_urlsafe(32)

        params = {
            "client_id": self.google_client_id,
            "redirect_uri": self.google_redirect_uri,
            "response_type": "code",
            "scope": " ".join(OAUTH_SCOPES),
            "state": state,
            "access_type": "offline",
            "prompt": "consent",
        }

        return f"{GOOGLE_AUTH_URL}?{urlencode(params)}"

    def get_oauth_scopes(self) -> list[str]:
        """Return the list of OAuth scopes used for authorization.

        Returns:
            List of OAuth scope strings.
        """
        return OAUTH_SCOPES.copy()

    async def handle_oauth_callback(
        self, code: str, http_client: Optional[object] = None
    ) -> UserSession:
        """Exchange OAuth authorization code for tokens and create user session.

        Args:
            code: The authorization code from Google OAuth callback.
            http_client: Optional HTTP client for making requests (for testing).

        Returns:
            UserSession containing user info and tokens.

        Raises:
            ValueError: If token exchange fails or user info cannot be retrieved.
        """
        import httpx

        client = http_client or httpx.AsyncClient()
        should_close = http_client is None

        try:
            # Exchange authorization code for tokens
            token_data = {
                "client_id": self.google_client_id,
                "client_secret": self.google_client_secret,
                "code": code,
                "grant_type": "authorization_code",
                "redirect_uri": self.google_redirect_uri,
            }

            token_response = await client.post(GOOGLE_TOKEN_URL, data=token_data)

            if token_response.status_code != 200:
                raise ValueError(
                    f"Token exchange failed: {token_response.text}"
                )

            tokens = token_response.json()

            # Get user info from Google
            headers = {"Authorization": f"Bearer {tokens['access_token']}"}
            userinfo_response = await client.get(GOOGLE_USERINFO_URL, headers=headers)

            if userinfo_response.status_code != 200:
                raise ValueError(
                    f"Failed to get user info: {userinfo_response.text}"
                )

            userinfo = userinfo_response.json()

            # Create or update Cognito user session
            user_session = await self._create_cognito_session(userinfo, tokens)

            return user_session

        finally:
            if should_close and hasattr(client, "aclose"):
                await client.aclose()

    async def _create_cognito_session(
        self, userinfo: dict, google_tokens: dict
    ) -> UserSession:
        """Create or update user session in Cognito.

        Args:
            userinfo: User information from Google.
            google_tokens: OAuth tokens from Google.

        Returns:
            UserSession with Cognito and Google tokens.
        """
        user_id = userinfo.get("id", userinfo.get("sub"))
        email = userinfo.get("email", "")
        display_name = userinfo.get("name", "")

        # Calculate expiration
        expires_in = google_tokens.get("expires_in", 3600)
        expires_at = datetime.utcnow() + timedelta(seconds=expires_in)

        # Create AuthTokens
        auth_tokens = AuthTokens(
            access_token=google_tokens.get("access_token", ""),
            refresh_token=google_tokens.get("refresh_token", ""),
            id_token=google_tokens.get("id_token", ""),
            expires_in=expires_in,
            gmail_token=google_tokens.get("access_token", ""),
            token_type=google_tokens.get("token_type", "Bearer"),
        )

        # Create UserSession
        return UserSession(
            user_id=user_id,
            email=email,
            tokens=auth_tokens,
            created_at=datetime.utcnow(),
            expires_at=expires_at,
            display_name=display_name,
        )


    async def refresh_session(self, refresh_token: str) -> AuthTokens:
        """Refresh expired access tokens using refresh token.

        Args:
            refresh_token: The refresh token from previous authentication.

        Returns:
            New AuthTokens with refreshed access token.

        Raises:
            ValueError: If refresh fails due to invalid or expired refresh token.
        """
        import httpx

        async with httpx.AsyncClient() as client:
            token_data = {
                "client_id": self.google_client_id,
                "client_secret": self.google_client_secret,
                "refresh_token": refresh_token,
                "grant_type": "refresh_token",
            }

            response = await client.post(GOOGLE_TOKEN_URL, data=token_data)

            if response.status_code != 200:
                raise ValueError(f"Token refresh failed: {response.text}")

            tokens = response.json()

            return AuthTokens(
                access_token=tokens.get("access_token", ""),
                refresh_token=refresh_token,  # Google doesn't return new refresh token
                id_token=tokens.get("id_token", ""),
                expires_in=tokens.get("expires_in", 3600),
                gmail_token=tokens.get("access_token", ""),
                token_type=tokens.get("token_type", "Bearer"),
            )

    async def validate_token(self, access_token: str) -> TokenValidationResult:
        """Validate access token and return user information.

        Args:
            access_token: The access token to validate.

        Returns:
            TokenValidationResult with validation status and user info.
        """
        import httpx

        async with httpx.AsyncClient() as client:
            headers = {"Authorization": f"Bearer {access_token}"}
            response = await client.get(GOOGLE_USERINFO_URL, headers=headers)

            if response.status_code != 200:
                return TokenValidationResult(
                    is_valid=False,
                    error=f"Token validation failed: {response.status_code}",
                )

            userinfo = response.json()

            return TokenValidationResult(
                is_valid=True,
                user_id=userinfo.get("id", userinfo.get("sub")),
                email=userinfo.get("email"),
            )

    async def logout(self, user_id: str, access_token: Optional[str] = None) -> bool:
        """Revoke tokens and clear user session.

        Args:
            user_id: The user ID to logout.
            access_token: Optional access token to revoke.

        Returns:
            True if logout was successful.
        """
        if access_token:
            import httpx

            # Revoke the Google OAuth token
            async with httpx.AsyncClient() as client:
                revoke_url = "https://oauth2.googleapis.com/revoke"
                try:
                    await client.post(
                        revoke_url,
                        data={"token": access_token},
                        headers={"Content-Type": "application/x-www-form-urlencoded"},
                    )
                except Exception:
                    # Token revocation is best-effort
                    pass

        # Clear any Cognito session if configured
        if self.user_pool_id and self.client_id:
            try:
                self.cognito.admin_user_global_sign_out(
                    UserPoolId=self.user_pool_id,
                    Username=user_id,
                )
            except ClientError:
                # User might not exist in Cognito or already signed out
                pass

        return True

    def is_token_expired(self, session: UserSession) -> bool:
        """Check if the session token is expired.

        Args:
            session: The user session to check.

        Returns:
            True if the token is expired, False otherwise.
        """
        return datetime.utcnow() >= session.expires_at

    async def ensure_valid_session(self, session: UserSession) -> UserSession:
        """Ensure session has valid tokens, refreshing if necessary.

        This method checks if the current session's tokens are expired and
        automatically refreshes them if a valid refresh token is available.

        Args:
            session: The current user session.

        Returns:
            UserSession with valid tokens (either original or refreshed).

        Raises:
            ValueError: If tokens are expired and cannot be refreshed.
        """
        if not self.is_token_expired(session):
            return session

        # Token is expired, try to refresh
        if not session.tokens.refresh_token:
            raise ValueError("Session expired and no refresh token available")

        try:
            new_tokens = await self.refresh_session(session.tokens.refresh_token)

            # Calculate new expiration
            expires_at = datetime.utcnow() + timedelta(seconds=new_tokens.expires_in)

            # Return updated session
            return UserSession(
                user_id=session.user_id,
                email=session.email,
                tokens=new_tokens,
                created_at=session.created_at,
                expires_at=expires_at,
                display_name=session.display_name,
            )
        except ValueError as e:
            raise ValueError(f"Failed to refresh expired session: {e}") from e

    async def create_or_update_cognito_user(
        self, user_id: str, email: str, display_name: Optional[str] = None
    ) -> bool:
        """Create or update a user in Cognito User Pool.

        This method ensures the user exists in Cognito for session management.

        Args:
            user_id: Unique user identifier (from Google).
            email: User's email address.
            display_name: Optional display name.

        Returns:
            True if user was created or updated successfully.
        """
        if not self.user_pool_id:
            return False

        try:
            # Try to get existing user
            self.cognito.admin_get_user(
                UserPoolId=self.user_pool_id,
                Username=user_id,
            )
            # User exists, update attributes if needed
            attributes = [
                {"Name": "email", "Value": email},
                {"Name": "email_verified", "Value": "true"},
            ]
            if display_name:
                attributes.append({"Name": "name", "Value": display_name})

            self.cognito.admin_update_user_attributes(
                UserPoolId=self.user_pool_id,
                Username=user_id,
                UserAttributes=attributes,
            )
            return True

        except self.cognito.exceptions.UserNotFoundException:
            # Create new user
            try:
                attributes = [
                    {"Name": "email", "Value": email},
                    {"Name": "email_verified", "Value": "true"},
                ]
                if display_name:
                    attributes.append({"Name": "name", "Value": display_name})

                self.cognito.admin_create_user(
                    UserPoolId=self.user_pool_id,
                    Username=user_id,
                    UserAttributes=attributes,
                    MessageAction="SUPPRESS",  # Don't send welcome email
                )
                return True
            except ClientError:
                return False

        except ClientError:
            return False

    async def revoke_all_tokens(
        self, user_id: str, access_token: Optional[str] = None
    ) -> bool:
        """Revoke all tokens for a user (both Google and Cognito).

        This method performs a complete logout by revoking:
        1. Google OAuth tokens
        2. Cognito user sessions

        Args:
            user_id: The user ID to revoke tokens for.
            access_token: Optional Google access token to revoke.

        Returns:
            True if all revocations were successful or best-effort completed.
        """
        google_revoked = True
        cognito_revoked = True

        # Revoke Google token
        if access_token:
            import httpx

            async with httpx.AsyncClient() as client:
                revoke_url = "https://oauth2.googleapis.com/revoke"
                try:
                    response = await client.post(
                        revoke_url,
                        data={"token": access_token},
                        headers={"Content-Type": "application/x-www-form-urlencoded"},
                    )
                    google_revoked = response.status_code == 200
                except Exception:
                    google_revoked = False

        # Revoke Cognito sessions
        if self.user_pool_id:
            try:
                self.cognito.admin_user_global_sign_out(
                    UserPoolId=self.user_pool_id,
                    Username=user_id,
                )
            except ClientError:
                cognito_revoked = False

        return google_revoked and cognito_revoked

    def get_session_time_remaining(self, session: UserSession) -> int:
        """Get the remaining time in seconds until session expires.

        Args:
            session: The user session to check.

        Returns:
            Remaining seconds until expiration, or 0 if already expired.
        """
        remaining = (session.expires_at - datetime.utcnow()).total_seconds()
        return max(0, int(remaining))

    def should_refresh_token(
        self, session: UserSession, threshold_seconds: int = 300
    ) -> bool:
        """Check if token should be proactively refreshed.

        This method helps implement proactive token refresh to avoid
        interruptions during user operations.

        Args:
            session: The user session to check.
            threshold_seconds: Refresh if less than this many seconds remain.
                             Default is 5 minutes (300 seconds).

        Returns:
            True if token should be refreshed proactively.
        """
        remaining = self.get_session_time_remaining(session)
        return remaining <= threshold_seconds
