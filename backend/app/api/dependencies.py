"""FastAPI dependencies for authentication and authorization."""

from typing import Annotated, NamedTuple

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.auth.service import AuthService
from app.config import settings


# HTTP Bearer token security scheme
security = HTTPBearer()


class AuthenticatedUser(NamedTuple):
    """Authenticated user with user_id and access token."""
    user_id: str
    access_token: str


def get_auth_service() -> AuthService:
    """Dependency to get AuthService instance.
    
    Returns:
        Configured AuthService instance.
    """
    return AuthService(
        user_pool_id=settings.cognito_user_pool_id,
        client_id=settings.cognito_client_id,
        google_client_id=settings.google_client_id,
        google_client_secret=settings.google_client_secret,
        google_redirect_uri=settings.google_redirect_uri,
    )


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(security)],
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> AuthenticatedUser:
    """Validate authentication token and return user info with token.
    
    Args:
        credentials: HTTP Bearer token credentials from request header.
        auth_service: AuthService instance for token validation.
    
    Returns:
        AuthenticatedUser with user_id and access_token.
    
    Raises:
        HTTPException: 401 Unauthorized if token is missing, invalid, or expired.
    """
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token = credentials.credentials
    
    # Validate the token
    validation_result = await auth_service.validate_token(access_token)
    
    if not validation_result.is_valid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=validation_result.error or "Invalid authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    if not validation_result.user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token validation succeeded but user_id not found",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    return AuthenticatedUser(user_id=validation_result.user_id, access_token=access_token)


async def get_current_user_id(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(security)],
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> str:
    """Validate authentication token and extract user_id.
    
    This dependency validates the Bearer token from the Authorization header
    and returns the authenticated user's ID.
    
    Args:
        credentials: HTTP Bearer token credentials from request header.
        auth_service: AuthService instance for token validation.
    
    Returns:
        The authenticated user's ID.
    
    Raises:
        HTTPException: 401 Unauthorized if token is missing, invalid, or expired.
    """
    user = await get_current_user(credentials, auth_service)
    return user.user_id


# Type aliases for dependency injection
CurrentUserId = Annotated[str, Depends(get_current_user_id)]
CurrentUser = Annotated[AuthenticatedUser, Depends(get_current_user)]
