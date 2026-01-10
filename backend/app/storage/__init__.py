"""Storage service package."""

from .dynamodb_service import DynamoDBConfig, EmailStorageService

__all__ = ["DynamoDBConfig", "EmailStorageService"]
