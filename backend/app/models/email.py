"""Email-related Pydantic models."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from .enums import (
    ActionItemStatus,
    ActionType,
    EmailCategory,
    PriorityLevel,
    Sentiment,
    UrgencyLevel,
)


class EmailMetadata(BaseModel):
    """Metadata for an email message."""

    message_id: str = Field(..., description="Gmail message ID")
    thread_id: str = Field(..., description="Gmail thread ID")
    sender: str = Field(..., description="Sender email address")
    sender_name: str = Field(default="", description="Sender display name")
    recipients: list[str] = Field(default_factory=list, description="List of recipient emails")
    subject: str = Field(..., description="Email subject line")
    date: datetime = Field(..., description="Email date/time")
    labels: list[str] = Field(default_factory=list, description="Gmail labels")
    snippet: str = Field(default="", description="Email preview snippet")
    has_attachments: bool = Field(default=False, description="Whether email has attachments")


class Email(BaseModel):
    """Complete email model with content."""

    metadata: EmailMetadata = Field(..., description="Email metadata")
    body_plain: str = Field(..., description="Plain text email body")
    body_html: Optional[str] = Field(default=None, description="HTML email body")
    attachments: list[dict[str, str]] = Field(
        default_factory=list, description="List of attachment info"
    )


class EmailSummary(BaseModel):
    """AI-generated summary of an email."""

    email_id: str = Field(..., description="Reference to the email message ID")
    key_points: list[str] = Field(
        default_factory=list, description="Key points extracted from email"
    )
    sender_context: str = Field(default="", description="Context about the sender")
    urgency_level: UrgencyLevel = Field(
        default=UrgencyLevel.NO_RUSH, description="Urgency level of the email"
    )
    sentiment: Sentiment = Field(
        default=Sentiment.NEUTRAL, description="Sentiment of the email"
    )
    category: EmailCategory = Field(
        default=EmailCategory.WORK, description="Category of the email"
    )


class Recommendation(BaseModel):
    """AI-generated recommendation for an email."""

    email_id: str = Field(..., description="Reference to the email message ID")
    action_type: ActionType = Field(..., description="Type of recommended action")
    suggestion: str = Field(..., description="Detailed suggestion text")
    priority: int = Field(
        default=5, ge=1, le=10, description="Priority score from 1-10"
    )
    deadline: Optional[str] = Field(
        default=None, description="Suggested deadline for action"
    )


class ActionItem(BaseModel):
    """Action item extracted from an email."""

    email_id: str = Field(..., description="Reference to the email message ID")
    task: str = Field(..., description="Description of the task")
    deadline: Optional[str] = Field(default=None, description="Task deadline if mentioned")
    assignee: Optional[str] = Field(default=None, description="Person assigned to the task")
    status: ActionItemStatus = Field(
        default=ActionItemStatus.PENDING, description="Current status of the action item"
    )


class EmailAnalysis(BaseModel):
    """Complete analysis results for an email."""

    summary: EmailSummary = Field(..., description="Email summary")
    recommendations: list[Recommendation] = Field(
        default_factory=list, description="List of recommendations"
    )
    action_items: list[ActionItem] = Field(
        default_factory=list, description="List of action items"
    )
    priority: PriorityLevel = Field(
        default=PriorityLevel.MEDIUM, description="Classified priority level"
    )


class EmailWithAnalysis(BaseModel):
    """Email combined with its analysis."""

    email: Email = Field(..., description="The email content")
    analysis: Optional[EmailAnalysis] = Field(
        default=None, description="AI analysis results"
    )
