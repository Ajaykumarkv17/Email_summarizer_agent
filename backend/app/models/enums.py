"""Enumeration types for the email agent."""

from enum import Enum


class PriorityLevel(str, Enum):
    """Email priority classification levels."""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class UrgencyLevel(str, Enum):
    """Urgency level for email analysis."""

    IMMEDIATE = "immediate"
    TODAY = "today"
    THIS_WEEK = "this_week"
    NO_RUSH = "no_rush"


class Sentiment(str, Enum):
    """Email sentiment classification."""

    POSITIVE = "positive"
    NEUTRAL = "neutral"
    NEGATIVE = "negative"
    URGENT = "urgent"


class SentimentType(str, Enum):
    """Sentiment type for email analysis (alias for Sentiment)."""

    POSITIVE = "positive"
    NEUTRAL = "neutral"
    NEGATIVE = "negative"


class EmailCategory(str, Enum):
    """Email category classification."""

    WORK = "work"
    PERSONAL = "personal"
    PROMOTIONAL = "promotional"
    TRANSACTIONAL = "transactional"
    SOCIAL = "social"


class ActionType(str, Enum):
    """Recommended action types for emails."""

    REPLY = "reply"
    FORWARD = "forward"
    ARCHIVE = "archive"
    FOLLOW_UP = "follow_up"
    DELEGATE = "delegate"
    READ = "read"
    SCHEDULE = "schedule"
    CREATE_TASK = "create_task"


class ActionItemStatus(str, Enum):
    """Status of an action item."""

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
