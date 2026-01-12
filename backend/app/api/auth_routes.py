"""Authentication API routes."""

from typing import Optional

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

from app.auth.service import AuthService
from app.config import settings


router = APIRouter(prefix="/api/auth", tags=["authentication"])


class OAuthUrlResponse(BaseModel):
    """Response containing OAuth authorization URL."""
    url: str
    state: str


class OAuthCallbackRequest(BaseModel):
    """Request body for OAuth callback."""
    code: str


class OAuthCallbackResponse(BaseModel):
    """Response from OAuth callback with tokens and user info."""
    access_token: str
    refresh_token: str
    expires_in: int
    user: dict


class LogoutRequest(BaseModel):
    """Request body for logout (optional)."""
    pass


def get_auth_service() -> AuthService:
    """Get configured AuthService instance."""
    return AuthService(
        google_client_id=settings.google_client_id,
        google_client_secret=settings.google_client_secret,
        google_redirect_uri=settings.google_redirect_uri,
        user_pool_id=settings.cognito_user_pool_id,
        client_id=settings.cognito_client_id,
    )


@router.get("/oauth-url", response_model=OAuthUrlResponse)
async def get_oauth_url() -> OAuthUrlResponse:
    """Get Google OAuth authorization URL.
    
    Returns:
        OAuthUrlResponse with authorization URL and state parameter.
    """
    auth_service = get_auth_service()
    
    import secrets
    state = secrets.token_urlsafe(32)
    
    url = auth_service.generate_oauth_url(state=state)
    
    return OAuthUrlResponse(url=url, state=state)


@router.post("/callback", response_model=OAuthCallbackResponse)
async def oauth_callback(request: OAuthCallbackRequest) -> OAuthCallbackResponse:
    """Handle OAuth callback and exchange code for tokens.
    
    Args:
        request: OAuth callback request with authorization code.
    
    Returns:
        OAuthCallbackResponse with tokens and user information.
    
    Raises:
        HTTPException: 400 if code exchange fails.
    """
    auth_service = get_auth_service()
    
    try:
        session = await auth_service.handle_oauth_callback(code=request.code)
        
        return OAuthCallbackResponse(
            access_token=session.tokens.access_token,
            refresh_token=session.tokens.refresh_token,
            expires_in=session.tokens.expires_in,
            user={
                "user_id": session.user_id,
                "email": session.email,
                "display_name": session.display_name,
            },
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Authentication failed: {str(e)}",
        )


@router.post("/logout")
async def logout() -> dict:
    """Logout the current user.
    
    Note: This endpoint is best-effort. Token revocation may fail
    but the client should still clear local tokens.
    
    Returns:
        Success message.
    """
    # In a real implementation, we would:
    # 1. Get the current user from the token
    # 2. Revoke their tokens
    # For now, we just return success and let the client clear tokens
    return {"success": True, "message": "Logged out successfully"}


@router.post("/refresh")
async def refresh_token(refresh_token: str) -> dict:
    """Refresh access token using refresh token.
    
    Args:
        refresh_token: The refresh token.
    
    Returns:
        New access token and expiration.
    
    Raises:
        HTTPException: 401 if refresh fails.
    """
    auth_service = get_auth_service()
    
    try:
        tokens = await auth_service.refresh_session(refresh_token)
        
        return {
            "access_token": tokens.access_token,
            "expires_in": tokens.expires_in,
        }
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
        )
