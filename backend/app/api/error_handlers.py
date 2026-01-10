"""Error handling middleware and exception handlers for the API."""

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from app.models import ErrorResponse


def register_error_handlers(app: FastAPI) -> None:
    """Register error handlers for the FastAPI application.
    
    Args:
        app: FastAPI application instance
    """
    
    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        """Handle request validation errors (422).
        
        Args:
            request: The request that caused the error
            exc: The validation error exception
        
        Returns:
            JSONResponse with error details
        """
        error_details = []
        for error in exc.errors():
            error_details.append({
                "loc": error.get("loc"),
                "msg": error.get("msg"),
                "type": error.get("type"),
            })
        
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "error": "Validation error",
                "detail": f"Invalid request data: {error_details}",
                "status_code": status.HTTP_422_UNPROCESSABLE_ENTITY,
            },
        )
    
    @app.exception_handler(ValidationError)
    async def pydantic_validation_exception_handler(
        request: Request, exc: ValidationError
    ) -> JSONResponse:
        """Handle Pydantic validation errors.
        
        Args:
            request: The request that caused the error
            exc: The validation error exception
        
        Returns:
            JSONResponse with error details
        """
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "error": "Data validation error",
                "detail": str(exc),
                "status_code": status.HTTP_422_UNPROCESSABLE_ENTITY,
            },
        )
    
    @app.exception_handler(ValueError)
    async def value_error_handler(
        request: Request, exc: ValueError
    ) -> JSONResponse:
        """Handle ValueError exceptions (400).
        
        Args:
            request: The request that caused the error
            exc: The ValueError exception
        
        Returns:
            JSONResponse with error details
        """
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={
                "error": "Bad request",
                "detail": str(exc),
                "status_code": status.HTTP_400_BAD_REQUEST,
            },
        )
    
    @app.exception_handler(KeyError)
    async def key_error_handler(
        request: Request, exc: KeyError
    ) -> JSONResponse:
        """Handle KeyError exceptions (404).
        
        Args:
            request: The request that caused the error
            exc: The KeyError exception
        
        Returns:
            JSONResponse with error details
        """
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={
                "error": "Resource not found",
                "detail": f"Missing key: {str(exc)}",
                "status_code": status.HTTP_404_NOT_FOUND,
            },
        )
    
    @app.exception_handler(PermissionError)
    async def permission_error_handler(
        request: Request, exc: PermissionError
    ) -> JSONResponse:
        """Handle PermissionError exceptions (403).
        
        Args:
            request: The request that caused the error
            exc: The PermissionError exception
        
        Returns:
            JSONResponse with error details
        """
        return JSONResponse(
            status_code=status.HTTP_403_FORBIDDEN,
            content={
                "error": "Forbidden",
                "detail": str(exc),
                "status_code": status.HTTP_403_FORBIDDEN,
            },
        )
    
    @app.exception_handler(Exception)
    async def general_exception_handler(
        request: Request, exc: Exception
    ) -> JSONResponse:
        """Handle all other exceptions (500).
        
        Args:
            request: The request that caused the error
            exc: The exception
        
        Returns:
            JSONResponse with error details
        """
        # Log the error (in production, use proper logging)
        print(f"Unhandled exception: {type(exc).__name__}: {str(exc)}")
        
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "error": "Internal server error",
                "detail": "An unexpected error occurred. Please try again later.",
                "status_code": status.HTTP_500_INTERNAL_SERVER_ERROR,
            },
        )
