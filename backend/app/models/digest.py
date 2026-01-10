"""Daily digest and preferences Pydantic models."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from .email import ActionItem, Recommendation
from .enums import PriorityLevel


class PriorityBreakdown(BaseModel):
    """Breakdown of emails by priority level."""

    critical: int = Field(default=0, description="Count of critical priority emails")
    high: int = Field(default=0, description="Count of high priority emails")
    medium: int = Field(default=0, description="Count of medium priority emails")
    low: int = Field(default=0, description="Count of low priority emails")

    @property
    def total(self) -> int:
        """Calculate total email count."""
        return self.critical + self.high + self.medium + self.low


class DailyDigest(BaseModel):
    """Daily email digest summary."""

    date: str = Field(..., description="Date of the digest (YYYY-MM-DD)")
    total_emails: int = Field(default=0, description="Total number of emails")
    by_priority: PriorityBreakdown = Field(
        default_factory=PriorityBreakdown, description="Email count by priority"
    )
    top_action_items: list[ActionItem] = Field(
        default_factory=list, description="Top action items from emails"
    )
    key_recommendations: list[Recommendation] = Field(
        default_factory=list, description="Key recommendations"
    )
    summary: str = Field(default="", description="AI-generated summary of the day's emails")
    created_at: datetime = Field(
        default_factory=datetime.utcnow, description="Digest creation timestamp"
    )


class UserPreferences(BaseModel):
    """User preferences for email prioritization and recommendations."""

    user_id: str = Field(..., description="User identifier")
    important_senders: list[str] = Field(
        default_factory=list, description="List of important sender email addresses"
    )
    priority_keywords: list[str] = Field(
        default_factory=list, description="Keywords indicating high priority"
    )
    sender_weights: dict[str, float] = Field(
        default_factory=dict, description="Learned sender importance weights"
    )
    response_preferences: dict[str, str] = Field(
        default_factory=dict, description="User response time preferences"
    )
    default_priority: PriorityLevel = Field(
        default=PriorityLevel.MEDIUM, description="Default priority for unclassified emails"
    )
    created_at: Optional[datetime] = Field(default=None, description="Creation timestamp")
    updated_at: Optional[datetime] = Field(default=None, description="Last update timestamp")
