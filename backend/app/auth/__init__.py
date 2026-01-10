"""Authentication service package."""

from app.auth.service import (
    GMAIL_READONLY_SCOPE,
    OAUTH_SCOPES,
    AuthService,
)

__all__ = [
    "AuthService",
    "GMAIL_READONLY_SCOPE",
    "OAUTH_SCOPES",
]
