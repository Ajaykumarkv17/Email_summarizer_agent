"""Authentication-related Pydantic models."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class AuthTokens(BaseModel):
    """Authentication tokens from OAuth flow."""

    access_token: str = Field(..., description="JWT access token")
    refresh_token: str = Field(..., description="Refresh token for obtaining new access tokens")
    id_token: str = Field(..., description="ID token containing user claims")
    expires_in: int = Field(..., description="Token expiration time in seconds")
    gmail_token: str = Field(..., description="Google OAuth token for Gmail API access")
    token_type: str = Field(default="Bearer", description="Token type")


class UserSession(BaseModel):
    """User session information."""

    user_id: str = Field(..., description="Unique user identifier")
    email: str = Field(..., description="User's email address")
    tokens: AuthTokens = Field(..., description="Authentication tokens")
    created_at: datetime = Field(
        default_factory=datetime.utcnow, description="Session creation timestamp"
    )
    expires_at: datetime = Field(..., description="Session expiration timestamp")
    display_name: Optional[str] = Field(default=None, description="User's display name")


class TokenValidationResult(BaseModel):
    """Result of token validation."""

    is_valid: bool = Field(..., description="Whether the token is valid")
    user_id: Optional[str] = Field(default=None, description="User ID if token is valid")
    email: Optional[str] = Field(default=None, description="User email if token is valid")
    error: Optional[str] = Field(default=None, description="Error message if validation failed")
