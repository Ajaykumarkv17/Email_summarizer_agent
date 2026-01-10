"""Pydantic data models package."""

from .api import (
    ChatRequest,
    ChatResponse,
    DigestResponse,
    EmailDetailResponse,
    EmailListResponse,
    ErrorResponse,
    PriorityUpdateRequest,
    SyncResponse,
)
from .auth import AuthTokens, TokenValidationResult, UserSession
from .digest import DailyDigest, PriorityBreakdown, UserPreferences
from .email import (
    ActionItem,
    Email,
    EmailAnalysis,
    EmailMetadata,
    EmailSummary,
    EmailWithAnalysis,
    Recommendation,
)
from .enums import (
    ActionItemStatus,
    ActionType,
    EmailCategory,
    PriorityLevel,
    Sentiment,
    UrgencyLevel,
)

__all__ = [
    # Enums
    "PriorityLevel",
    "UrgencyLevel",
    "Sentiment",
    "EmailCategory",
    "ActionType",
    "ActionItemStatus",
    # Email models
    "EmailMetadata",
    "Email",
    "EmailSummary",
    "Recommendation",
    "ActionItem",
    "EmailAnalysis",
    "EmailWithAnalysis",
    # Auth models
    "AuthTokens",
    "UserSession",
    "TokenValidationResult",
    # Digest models
    "PriorityBreakdown",
    "DailyDigest",
    "UserPreferences",
    # API models
    "EmailListResponse",
    "EmailDetailResponse",
    "DigestResponse",
    "ChatRequest",
    "ChatResponse",
    "PriorityUpdateRequest",
    "SyncResponse",
    "ErrorResponse",
]
