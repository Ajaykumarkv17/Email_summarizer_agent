"""API request and response Pydantic models."""

from typing import Optional

from pydantic import BaseModel, Field

from .digest import DailyDigest
from .email import ActionItem, EmailAnalysis, EmailWithAnalysis, Recommendation
from .enums import PriorityLevel


class EmailListResponse(BaseModel):
    """Response model for email list endpoint."""

    emails: list[EmailWithAnalysis] = Field(
        default_factory=list, description="List of emails with analysis"
    )
    total: int = Field(default=0, description="Total number of emails matching query")
    page: int = Field(default=1, description="Current page number")
    page_size: int = Field(default=20, description="Number of items per page")
    has_more: bool = Field(default=False, description="Whether more pages exist")


class EmailDetailResponse(BaseModel):
    """Response model for email detail endpoint."""

    email: dict = Field(..., description="Email content")
    summary: dict = Field(..., description="Email summary")
    recommendations: list[Recommendation] = Field(
        default_factory=list, description="List of recommendations"
    )
    action_items: list[ActionItem] = Field(
        default_factory=list, description="List of action items"
    )
    priority: PriorityLevel = Field(
        default=PriorityLevel.MEDIUM, description="Email priority"
    )


class DigestResponse(BaseModel):
    """Response model for daily digest endpoint."""

    date: str = Field(..., description="Digest date")
    total_emails: int = Field(default=0, description="Total emails in digest")
    by_priority: dict[str, int] = Field(
        default_factory=dict, description="Email count by priority"
    )
    top_action_items: list[dict] = Field(
        default_factory=list, description="Top action items"
    )
    key_recommendations: list[dict] = Field(
        default_factory=list, description="Key recommendations"
    )
    summary: str = Field(default="", description="AI-generated summary")


class ChatRequest(BaseModel):
    """Request model for chat endpoint."""

    message: str = Field(..., min_length=1, description="User message to the agent")
    session_id: Optional[str] = Field(
        default=None, description="Session ID for conversation continuity"
    )


class ChatResponse(BaseModel):
    """Response model for chat endpoint."""

    response: str = Field(..., description="Agent response message")
    session_id: str = Field(..., description="Session ID for conversation continuity")


class PriorityUpdateRequest(BaseModel):
    """Request model for updating email priority."""

    priority: PriorityLevel = Field(..., description="New priority level")


class SyncResponse(BaseModel):
    """Response model for email sync endpoint."""

    success: bool = Field(..., description="Whether sync was successful")
    emails_synced: int = Field(default=0, description="Number of emails synced")
    message: str = Field(default="", description="Status message")


class ErrorResponse(BaseModel):
    """Standard error response model."""

    error: str = Field(..., description="Error message")
    detail: Optional[str] = Field(default=None, description="Detailed error information")
    status_code: int = Field(..., description="HTTP status code")
