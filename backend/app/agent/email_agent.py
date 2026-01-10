"""Email Agent Service using Strands Agents SDK.

This module implements the core email analysis agent using Strands Agents
with Amazon Bedrock Nova Pro model.
"""

import logging
from typing import Any

from strands import Agent, tool
from strands.models.bedrock import BedrockModel

from app.config import settings
from app.models.enums import (
    ActionType,
    EmailCategory,
    PriorityLevel,
    SentimentType,
)

logger = logging.getLogger(__name__)

# System prompt for the email agent
EMAIL_AGENT_SYSTEM_PROMPT = """You are an intelligent email assistant that helps users manage their inbox efficiently.

Your capabilities include:
1. Analyzing emails to extract key information (sender, subject, content summary)
2. Classifying email priority based on urgency, sender importance, and content
3. Generating actionable recommendations for how to handle emails
4. Categorizing emails into appropriate categories (work, personal, promotional, etc.)
5. Detecting sentiment and urgency in email content

When analyzing emails:
- Be thorough but concise in your summaries
- Consider the context and relationships between emails
- Prioritize based on deadlines, sender importance, and content urgency
- Provide clear, actionable recommendations

Always use the provided tools to perform analysis tasks.
"""


@tool
def analyze_email(
    email_id: str,
    sender: str,
    subject: str,
    body: str,
    received_at: str,
) -> dict[str, Any]:
    """Analyze an email to extract key information and generate a summary.

    Args:
        email_id: Unique identifier for the email
        sender: Email sender address
        subject: Email subject line
        body: Full email body content
        received_at: ISO format timestamp when email was received
    """
    logger.info(f"Analyzing email {email_id} from {sender}")

    topics = _extract_topics(subject, body)
    sentiment = _detect_sentiment(body)
    is_urgent = _check_urgency(subject, body)
    summary = _generate_summary(subject, body)
    requires_response = _requires_response(body)

    return {
        "email_id": email_id,
        "sender": sender,
        "subject": subject,
        "summary": summary,
        "topics": topics,
        "sentiment": sentiment,
        "is_urgent": is_urgent,
        "requires_response": requires_response,
        "received_at": received_at,
    }


@tool
def classify_priority(
    email_id: str,
    sender: str,
    subject: str,
    body: str,
    is_urgent: bool = False,
    sender_importance: str = "normal",
) -> dict[str, Any]:
    """Classify the priority level of an email.

    Args:
        email_id: Unique identifier for the email
        sender: Email sender address
        subject: Email subject line
        body: Full email body content
        is_urgent: Whether urgency was detected in the email
        sender_importance: Importance level of sender (high, normal, low)
    """
    logger.info(f"Classifying priority for email {email_id}")

    priority_score = 0.0
    factors = []

    # Factor 1: Urgency indicators
    if is_urgent:
        priority_score += 0.4
        factors.append("urgent_indicators_detected")

    # Factor 2: Sender importance
    if sender_importance == "high":
        priority_score += 0.3
        factors.append("high_importance_sender")
    elif sender_importance == "normal":
        priority_score += 0.1
        factors.append("normal_importance_sender")

    # Factor 3: Subject line keywords
    urgent_keywords = ["urgent", "asap", "immediate", "critical", "deadline", "important"]
    subject_lower = subject.lower()
    if any(keyword in subject_lower for keyword in urgent_keywords):
        priority_score += 0.2
        factors.append("urgent_subject_keywords")

    # Factor 4: Body content analysis
    body_lower = body.lower()
    if any(keyword in body_lower for keyword in urgent_keywords):
        priority_score += 0.1
        factors.append("urgent_body_keywords")

    # Determine priority level
    if priority_score >= 0.6:
        priority_level = PriorityLevel.HIGH
    elif priority_score >= 0.3:
        priority_level = PriorityLevel.MEDIUM
    else:
        priority_level = PriorityLevel.LOW

    confidence = min(0.5 + (len(factors) * 0.15), 1.0)

    return {
        "email_id": email_id,
        "priority_level": priority_level.value,
        "priority_score": round(priority_score, 2),
        "confidence": round(confidence, 2),
        "factors": factors,
    }


@tool
def generate_recommendation(
    email_id: str,
    sender: str,
    subject: str,
    body: str,
    priority_level: str,
    requires_response: bool = False,
    user_preferences: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Generate actionable recommendations for handling an email.

    Args:
        email_id: Unique identifier for the email
        sender: Email sender address
        subject: Email subject line
        body: Full email body content
        priority_level: Classified priority level (high, medium, low)
        requires_response: Whether the email requires a response
        user_preferences: Optional user preferences for recommendations
    """
    logger.info(f"Generating recommendations for email {email_id}")

    recommendations = []
    suggested_actions = []
    preference_applied = False

    # Apply user preferences first if provided
    if user_preferences:
        preference_result = _apply_user_preferences(
            sender, subject, body, priority_level, user_preferences
        )
        if preference_result:
            suggested_actions = preference_result["actions"]
            recommendations = preference_result["recommendations"]
            priority_level = preference_result.get("adjusted_priority", priority_level)
            preference_applied = True

    # If no preference was applied, use default logic
    if not preference_applied:
        # Determine primary action based on priority and response requirement
        if requires_response:
            if priority_level == PriorityLevel.HIGH.value:
                suggested_actions.append(ActionType.REPLY)
                recommendations.append(
                    "Respond to this email as soon as possible due to high priority."
                )
            elif priority_level == PriorityLevel.MEDIUM.value:
                suggested_actions.append(ActionType.REPLY)
                recommendations.append("Schedule time to respond to this email today.")
            else:
                suggested_actions.append(ActionType.REPLY)
                recommendations.append("Consider responding to this email when convenient.")
        else:
            if priority_level == PriorityLevel.HIGH.value:
                suggested_actions.append(ActionType.READ)
                recommendations.append("Review this email carefully - it appears important.")
            elif priority_level == PriorityLevel.MEDIUM.value:
                suggested_actions.append(ActionType.READ)
                recommendations.append("Read this email when you have a moment.")
            else:
                suggested_actions.append(ActionType.ARCHIVE)
                recommendations.append("This email can be archived for later reference.")

    # Check for meeting-related content
    meeting_keywords = ["meeting", "calendar", "schedule", "appointment", "call"]
    if any(keyword in body.lower() for keyword in meeting_keywords):
        if ActionType.SCHEDULE not in suggested_actions:
            suggested_actions.append(ActionType.SCHEDULE)
            recommendations.append("This email contains scheduling information.")

    # Check for task-related content
    task_keywords = ["task", "todo", "action item", "please do", "need you to"]
    if any(keyword in body.lower() for keyword in task_keywords):
        if ActionType.CREATE_TASK not in suggested_actions:
            suggested_actions.append(ActionType.CREATE_TASK)
            recommendations.append("This email contains action items.")

    category = _categorize_email(sender, subject, body)

    return {
        "email_id": email_id,
        "suggested_actions": [action.value for action in suggested_actions],
        "recommendations": recommendations,
        "category": category.value,
        "estimated_time_minutes": _estimate_handling_time(body, requires_response),
        "preference_applied": preference_applied,
    }


def _apply_user_preferences(
    sender: str,
    subject: str,
    body: str,
    priority_level: str,
    user_preferences: dict[str, Any],
) -> dict[str, Any] | None:
    """Apply user preferences to generate customized recommendations.

    Args:
        sender: Email sender address
        subject: Email subject line
        body: Email body content
        priority_level: Current priority level
        user_preferences: User preferences dictionary

    Returns:
        Dictionary with actions, recommendations, and adjusted priority, or None
    """
    actions: list[ActionType] = []
    recommendations: list[str] = []
    adjusted_priority = priority_level

    # Check sender-specific preferences
    sender_prefs = user_preferences.get("sender_preferences", {})
    if sender in sender_prefs:
        pref = sender_prefs[sender]

        # Auto-archive preference
        if pref.get("auto_archive"):
            actions = [ActionType.ARCHIVE]
            recommendations = [f"Auto-archiving based on your preference for {sender}."]
            return {
                "actions": actions,
                "recommendations": recommendations,
                "adjusted_priority": PriorityLevel.LOW.value,
            }

        # Priority boost preference
        if pref.get("priority_boost"):
            if priority_level == PriorityLevel.LOW.value:
                adjusted_priority = PriorityLevel.MEDIUM.value
            elif priority_level == PriorityLevel.MEDIUM.value:
                adjusted_priority = PriorityLevel.HIGH.value
            recommendations.append(f"Priority boosted: {sender} is marked as important.")

        # Auto-reply preference
        if pref.get("auto_reply"):
            actions.append(ActionType.REPLY)
            recommendations.append(f"Auto-reply suggested for emails from {sender}.")

    # Check important senders list
    important_senders = user_preferences.get("important_senders", [])
    if sender in important_senders and sender not in sender_prefs:
        if priority_level == PriorityLevel.LOW.value:
            adjusted_priority = PriorityLevel.MEDIUM.value
        recommendations.append(f"{sender} is in your important senders list.")

    # Check priority keywords
    priority_keywords = user_preferences.get("priority_keywords", [])
    combined_text = f"{subject} {body}".lower()
    matched_keywords = [kw for kw in priority_keywords if kw.lower() in combined_text]
    if matched_keywords:
        if priority_level == PriorityLevel.LOW.value:
            adjusted_priority = PriorityLevel.MEDIUM.value
        elif priority_level == PriorityLevel.MEDIUM.value:
            adjusted_priority = PriorityLevel.HIGH.value
        recommendations.append(
            f"Priority keywords detected: {', '.join(matched_keywords[:3])}."
        )

    # Check category preferences
    category_prefs = user_preferences.get("category_preferences", {})
    category = _categorize_email(sender, subject, body)
    if category.value in category_prefs:
        cat_pref = category_prefs[category.value]
        if cat_pref.get("auto_archive"):
            actions = [ActionType.ARCHIVE]
            recommendations.append(f"Auto-archiving {category.value} emails per your preference.")
            return {
                "actions": actions,
                "recommendations": recommendations,
                "adjusted_priority": PriorityLevel.LOW.value,
            }
        if cat_pref.get("low_priority"):
            adjusted_priority = PriorityLevel.LOW.value
            recommendations.append(f"{category.value} emails set to low priority per preference.")

    # Check sender weights for priority adjustment
    sender_weights = user_preferences.get("sender_weights", {})
    if sender in sender_weights:
        weight = sender_weights[sender]
        if weight >= 0.8:
            if priority_level != PriorityLevel.HIGH.value:
                adjusted_priority = PriorityLevel.HIGH.value
                recommendations.append(f"High priority sender (weight: {weight:.1f}).")
        elif weight <= 0.2:
            adjusted_priority = PriorityLevel.LOW.value
            recommendations.append(f"Low priority sender (weight: {weight:.1f}).")

    # Return None if no significant preferences were applied
    if not actions and not recommendations:
        return None

    return {
        "actions": actions,
        "recommendations": recommendations,
        "adjusted_priority": adjusted_priority,
    }


# Helper functions for email analysis

def _extract_topics(subject: str, body: str) -> list[str]:
    """Extract key topics from email subject and body."""
    topics = []
    combined_text = f"{subject} {body}".lower()

    topic_keywords = {
        "meeting": ["meeting", "calendar", "schedule", "appointment"],
        "project": ["project", "milestone", "deliverable", "deadline"],
        "finance": ["invoice", "payment", "budget", "expense", "cost"],
        "support": ["help", "issue", "problem", "support", "ticket"],
        "update": ["update", "status", "progress", "report"],
        "request": ["request", "please", "need", "require"],
    }

    for topic, keywords in topic_keywords.items():
        if any(keyword in combined_text for keyword in keywords):
            topics.append(topic)

    return topics if topics else ["general"]


def _detect_sentiment(body: str) -> str:
    """Detect sentiment in email body."""
    body_lower = body.lower()

    positive_words = ["thank", "great", "excellent", "happy", "pleased", "appreciate", "wonderful"]
    negative_words = ["sorry", "unfortunately", "problem", "issue", "concern", "disappointed"]

    positive_count = sum(1 for word in positive_words if word in body_lower)
    negative_count = sum(1 for word in negative_words if word in body_lower)

    if positive_count > negative_count:
        return SentimentType.POSITIVE.value
    elif negative_count > positive_count:
        return SentimentType.NEGATIVE.value
    return SentimentType.NEUTRAL.value


def _check_urgency(subject: str, body: str) -> bool:
    """Check for urgency indicators in email."""
    combined_text = f"{subject} {body}".lower()
    urgency_indicators = [
        "urgent", "asap", "immediate", "critical", "emergency",
        "deadline", "time-sensitive", "priority", "important"
    ]
    return any(indicator in combined_text for indicator in urgency_indicators)


def _generate_summary(subject: str, body: str) -> str:
    """Generate a brief summary of the email."""
    clean_body = body.strip().replace("\n", " ")
    if len(clean_body) <= 200:
        return clean_body
    return clean_body[:197] + "..."


def _requires_response(body: str) -> bool:
    """Determine if email requires a response."""
    body_lower = body.lower()
    response_indicators = [
        "please reply", "let me know", "get back to", "respond",
        "your thoughts", "what do you think", "can you", "could you",
        "would you", "?"
    ]
    return any(indicator in body_lower for indicator in response_indicators)


def _categorize_email(sender: str, subject: str, body: str) -> EmailCategory:
    """Categorize email based on content."""
    combined_text = f"{sender} {subject} {body}".lower()

    promo_indicators = ["unsubscribe", "sale", "discount", "offer", "deal", "promotion"]
    if any(indicator in combined_text for indicator in promo_indicators):
        return EmailCategory.PROMOTIONAL

    social_indicators = ["notification", "alert", "update from", "new message"]
    if any(indicator in combined_text for indicator in social_indicators):
        return EmailCategory.SOCIAL

    work_indicators = ["project", "meeting", "deadline", "report", "team", "client"]
    if any(indicator in combined_text for indicator in work_indicators):
        return EmailCategory.WORK

    return EmailCategory.PERSONAL


def _estimate_handling_time(body: str, requires_response: bool) -> int:
    """Estimate time in minutes to handle the email."""
    word_count = len(body.split())
    reading_time = max(1, word_count // 200)

    if requires_response:
        reading_time += 5

    return reading_time


# Pydantic models for structured responses

from pydantic import BaseModel, Field


class EmailClassificationResult(BaseModel):
    """Priority classification result for an email."""

    email_id: str = Field(..., description="ID of the classified email")
    priority_level: PriorityLevel = Field(..., description="Assigned priority level")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence score")
    factors: list[str] = Field(default_factory=list, description="Classification factors")


class EmailRecommendationResult(BaseModel):
    """Recommendation result for an email."""

    email_id: str = Field(..., description="ID of the email")
    suggested_actions: list[ActionType] = Field(..., description="Recommended actions")
    recommendations: list[str] = Field(..., description="Recommendation text")
    category: EmailCategory = Field(..., description="Email category")
    estimated_time_minutes: int = Field(default=1, ge=0, description="Estimated handling time")


class EmailAnalysisResult(BaseModel):
    """Complete analysis result for an email."""

    email_id: str = Field(..., description="ID of the analyzed email")
    sender: str = Field(..., description="Email sender")
    subject: str = Field(..., description="Email subject")
    summary: str = Field(..., description="Email summary")
    topics: list[str] = Field(default_factory=list, description="Detected topics")
    sentiment: SentimentType = Field(default=SentimentType.NEUTRAL, description="Sentiment")
    is_urgent: bool = Field(default=False, description="Whether urgent")
    requires_response: bool = Field(default=False, description="Whether response required")
    classification: EmailClassificationResult = Field(..., description="Priority classification")
    recommendation: EmailRecommendationResult = Field(..., description="Recommendations")


class DigestActionItem(BaseModel):
    """Action item for daily digest."""

    email_id: str = Field(..., description="Reference to the email message ID")
    task: str = Field(..., description="Description of the task")
    deadline: str | None = Field(default=None, description="Task deadline if mentioned")
    priority: int = Field(default=5, ge=1, le=10, description="Priority score from 1-10")
    source_subject: str = Field(default="", description="Subject of the source email")


class DigestRecommendation(BaseModel):
    """Recommendation for daily digest."""

    email_id: str = Field(..., description="Reference to the email message ID")
    action_type: ActionType = Field(..., description="Type of recommended action")
    suggestion: str = Field(..., description="Detailed suggestion text")
    priority: int = Field(default=5, ge=1, le=10, description="Priority score from 1-10")
    source_subject: str = Field(default="", description="Subject of the source email")


class DigestPriorityBreakdown(BaseModel):
    """Breakdown of emails by priority level for digest."""

    critical: int = Field(default=0, description="Count of critical priority emails")
    high: int = Field(default=0, description="Count of high priority emails")
    medium: int = Field(default=0, description="Count of medium priority emails")
    low: int = Field(default=0, description="Count of low priority emails")

    @property
    def total(self) -> int:
        """Calculate total email count."""
        return self.critical + self.high + self.medium + self.low


class DailyDigestResult(BaseModel):
    """Complete daily digest result."""

    date: str = Field(..., description="Date of the digest (YYYY-MM-DD)")
    total_emails: int = Field(default=0, description="Total number of emails")
    by_priority: DigestPriorityBreakdown = Field(
        default_factory=DigestPriorityBreakdown, description="Email count by priority"
    )
    top_action_items: list[DigestActionItem] = Field(
        default_factory=list, description="Top action items from emails"
    )
    key_recommendations: list[DigestRecommendation] = Field(
        default_factory=list, description="Key recommendations"
    )
    summary: str = Field(default="", description="AI-generated summary of the day's emails")


def _priority_to_int(priority: PriorityLevel) -> int:
    """Convert PriorityLevel to integer score (1-10)."""
    priority_scores = {
        PriorityLevel.CRITICAL: 10,
        PriorityLevel.HIGH: 8,
        PriorityLevel.MEDIUM: 5,
        PriorityLevel.LOW: 2,
    }
    return priority_scores.get(priority, 5)


class EmailAgentService:
    """Service class for the email analysis agent.

    This class wraps the Strands Agent with email-specific tools
    and provides methods for analyzing emails, classifying priority,
    and generating recommendations.
    """

    def __init__(
        self,
        model_id: str | None = None,
        region: str | None = None,
    ):
        """Initialize the EmailAgentService.

        Args:
            model_id: Bedrock model ID to use (defaults to Nova Pro)
            region: AWS region for Bedrock (defaults to settings)
        """
        self.model_id = model_id or settings.bedrock_model_id
        self.region = region or settings.aws_region

        self.model = BedrockModel(
            model_id=self.model_id,
            region_name=self.region,
        )

        self.agent = Agent(
            model=self.model,
            system_prompt=EMAIL_AGENT_SYSTEM_PROMPT,
            tools=[analyze_email, classify_priority, generate_recommendation],
        )

        logger.info(
            f"EmailAgentService initialized with model {self.model_id} in region {self.region}"
        )

    def analyze_single_email(
        self,
        email_id: str,
        sender: str,
        subject: str,
        body: str,
        received_at: str,
        user_preferences: dict[str, Any] | None = None,
    ) -> EmailAnalysisResult:
        """Analyze a single email and return structured analysis.

        Args:
            email_id: Unique identifier for the email
            sender: Email sender address
            subject: Email subject line
            body: Full email body content
            received_at: ISO format timestamp when email was received
            user_preferences: Optional user preferences

        Returns:
            EmailAnalysisResult with complete analysis
        """
        logger.info(f"Analyzing email {email_id}")

        # Analyze email
        analysis = analyze_email(
            email_id=email_id,
            sender=sender,
            subject=subject,
            body=body,
            received_at=received_at,
        )

        # Classify priority
        classification = classify_priority(
            email_id=email_id,
            sender=sender,
            subject=subject,
            body=body,
            is_urgent=analysis["is_urgent"],
            sender_importance="normal",
        )

        # Generate recommendations
        recommendation = generate_recommendation(
            email_id=email_id,
            sender=sender,
            subject=subject,
            body=body,
            priority_level=classification["priority_level"],
            requires_response=analysis["requires_response"],
            user_preferences=user_preferences,
        )

        return EmailAnalysisResult(
            email_id=email_id,
            sender=sender,
            subject=subject,
            summary=analysis["summary"],
            topics=analysis["topics"],
            sentiment=SentimentType(analysis["sentiment"]),
            is_urgent=analysis["is_urgent"],
            requires_response=analysis["requires_response"],
            classification=EmailClassificationResult(
                email_id=email_id,
                priority_level=PriorityLevel(classification["priority_level"]),
                confidence=classification["confidence"],
                factors=classification["factors"],
            ),
            recommendation=EmailRecommendationResult(
                email_id=email_id,
                suggested_actions=[ActionType(a) for a in recommendation["suggested_actions"]],
                recommendations=recommendation["recommendations"],
                category=EmailCategory(recommendation["category"]),
                estimated_time_minutes=recommendation["estimated_time_minutes"],
            ),
        )

    def classify_email_priority(
        self,
        email_id: str,
        sender: str,
        subject: str,
        body: str,
        sender_importance: str = "normal",
    ) -> EmailClassificationResult:
        """Classify the priority of an email.

        Args:
            email_id: Unique identifier for the email
            sender: Email sender address
            subject: Email subject line
            body: Full email body content
            sender_importance: Importance level of sender

        Returns:
            EmailClassificationResult with priority level and confidence
        """
        logger.info(f"Classifying priority for email {email_id}")

        is_urgent = _check_urgency(subject, body)

        result = classify_priority(
            email_id=email_id,
            sender=sender,
            subject=subject,
            body=body,
            is_urgent=is_urgent,
            sender_importance=sender_importance,
        )

        return EmailClassificationResult(
            email_id=result["email_id"],
            priority_level=PriorityLevel(result["priority_level"]),
            confidence=result["confidence"],
            factors=result["factors"],
        )

    def get_recommendations(
        self,
        email_id: str,
        sender: str,
        subject: str,
        body: str,
        priority_level: PriorityLevel,
        user_preferences: dict[str, Any] | None = None,
    ) -> EmailRecommendationResult:
        """Generate recommendations for handling an email.

        Args:
            email_id: Unique identifier for the email
            sender: Email sender address
            subject: Email subject line
            body: Full email body content
            priority_level: Classified priority level
            user_preferences: Optional user preferences

        Returns:
            EmailRecommendationResult with suggested actions
        """
        logger.info(f"Generating recommendations for email {email_id}")

        requires_response = _requires_response(body)

        result = generate_recommendation(
            email_id=email_id,
            sender=sender,
            subject=subject,
            body=body,
            priority_level=priority_level.value,
            requires_response=requires_response,
            user_preferences=user_preferences,
        )

        return EmailRecommendationResult(
            email_id=result["email_id"],
            suggested_actions=[ActionType(action) for action in result["suggested_actions"]],
            recommendations=result["recommendations"],
            category=EmailCategory(result["category"]),
            estimated_time_minutes=result["estimated_time_minutes"],
        )

    def process_email_batch(
        self,
        emails: list[dict[str, Any]],
        user_preferences: dict[str, Any] | None = None,
    ) -> list[EmailAnalysisResult]:
        """Process a batch of emails and return analyses.

        Args:
            emails: List of email dicts with id, sender, subject, body, received_at
            user_preferences: Optional user preferences

        Returns:
            List of EmailAnalysisResult objects
        """
        logger.info(f"Processing batch of {len(emails)} emails")

        analyses = []
        for email in emails:
            try:
                analysis = self.analyze_single_email(
                    email_id=email["id"],
                    sender=email["sender"],
                    subject=email["subject"],
                    body=email["body"],
                    received_at=email["received_at"],
                    user_preferences=user_preferences,
                )
                analyses.append(analysis)
            except Exception as e:
                logger.error(f"Error analyzing email {email.get('id')}: {e}")
                continue

        return analyses

    def generate_daily_digest(
        self,
        emails: list[dict[str, Any]],
        date: str,
        user_preferences: dict[str, Any] | None = None,
    ) -> "DailyDigestResult":
        """Generate a comprehensive daily digest from a set of emails.

        This method aggregates emails by priority, extracts top action items
        and recommendations, and generates an AI summary.

        Args:
            emails: List of email dicts with id, sender, subject, body, received_at
            date: Date string for the digest (YYYY-MM-DD format)
            user_preferences: Optional user preferences for personalization

        Returns:
            DailyDigestResult with aggregated data and AI summary
        """
        logger.info(f"Generating daily digest for {date} with {len(emails)} emails")

        # Process all emails to get analyses
        analyses = self.process_email_batch(emails, user_preferences)

        # Aggregate by priority
        priority_counts = {
            PriorityLevel.CRITICAL: 0,
            PriorityLevel.HIGH: 0,
            PriorityLevel.MEDIUM: 0,
            PriorityLevel.LOW: 0,
        }

        all_action_items: list[DigestActionItem] = []
        all_recommendations: list[DigestRecommendation] = []

        for analysis in analyses:
            # Count by priority
            priority = analysis.classification.priority_level
            priority_counts[priority] = priority_counts.get(priority, 0) + 1

            # Collect action items from recommendations that suggest tasks
            if ActionType.CREATE_TASK in analysis.recommendation.suggested_actions:
                action_item = DigestActionItem(
                    email_id=analysis.email_id,
                    task=f"Action required: {analysis.subject[:100]}",
                    deadline=None,
                    priority=_priority_to_int(priority),
                    source_subject=analysis.subject,
                )
                all_action_items.append(action_item)

            # Collect recommendations
            for rec_text in analysis.recommendation.recommendations:
                rec = DigestRecommendation(
                    email_id=analysis.email_id,
                    action_type=analysis.recommendation.suggested_actions[0]
                    if analysis.recommendation.suggested_actions
                    else ActionType.READ,
                    suggestion=rec_text,
                    priority=_priority_to_int(priority),
                    source_subject=analysis.subject,
                )
                all_recommendations.append(rec)

        # Sort and get top items
        all_action_items.sort(key=lambda x: x.priority, reverse=True)
        all_recommendations.sort(key=lambda x: x.priority, reverse=True)

        top_action_items = all_action_items[:5]  # Top 5 action items
        key_recommendations = all_recommendations[:5]  # Top 5 recommendations

        # Generate AI summary
        summary = self._generate_digest_summary(
            total_emails=len(emails),
            priority_counts=priority_counts,
            top_action_items=top_action_items,
            key_recommendations=key_recommendations,
        )

        return DailyDigestResult(
            date=date,
            total_emails=len(emails),
            by_priority=DigestPriorityBreakdown(
                critical=priority_counts[PriorityLevel.CRITICAL],
                high=priority_counts[PriorityLevel.HIGH],
                medium=priority_counts[PriorityLevel.MEDIUM],
                low=priority_counts[PriorityLevel.LOW],
            ),
            top_action_items=top_action_items,
            key_recommendations=key_recommendations,
            summary=summary,
        )

    def _generate_digest_summary(
        self,
        total_emails: int,
        priority_counts: dict[PriorityLevel, int],
        top_action_items: list["DigestActionItem"],
        key_recommendations: list["DigestRecommendation"],
    ) -> str:
        """Generate an AI summary for the daily digest.

        Args:
            total_emails: Total number of emails in the digest
            priority_counts: Count of emails by priority level
            top_action_items: Top action items extracted
            key_recommendations: Key recommendations

        Returns:
            AI-generated summary string
        """
        if total_emails == 0:
            return "No new emails to summarize for today."

        # Build summary based on priority distribution
        critical_count = priority_counts.get(PriorityLevel.CRITICAL, 0)
        high_count = priority_counts.get(PriorityLevel.HIGH, 0)
        medium_count = priority_counts.get(PriorityLevel.MEDIUM, 0)
        low_count = priority_counts.get(PriorityLevel.LOW, 0)

        summary_parts = []

        # Opening statement
        summary_parts.append(f"You have {total_emails} email(s) to review today.")

        # Priority breakdown
        if critical_count > 0:
            summary_parts.append(
                f"{critical_count} critical email(s) require immediate attention."
            )
        if high_count > 0:
            summary_parts.append(f"{high_count} high priority email(s) need your focus.")
        if medium_count > 0:
            summary_parts.append(f"{medium_count} medium priority email(s) can be addressed today.")
        if low_count > 0:
            summary_parts.append(f"{low_count} low priority email(s) can wait.")

        # Action items summary
        if top_action_items:
            summary_parts.append(
                f"There are {len(top_action_items)} action item(s) requiring your attention."
            )

        # Recommendations summary
        if key_recommendations:
            action_types = set(rec.action_type.value for rec in key_recommendations)
            if "reply" in action_types:
                reply_count = sum(
                    1 for rec in key_recommendations if rec.action_type == ActionType.REPLY
                )
                summary_parts.append(f"{reply_count} email(s) may need a response.")

        return " ".join(summary_parts)


# Singleton instance
_email_agent_service: EmailAgentService | None = None


def get_email_agent_service() -> EmailAgentService:
    """Get or create the singleton EmailAgentService instance."""
    global _email_agent_service
    if _email_agent_service is None:
        _email_agent_service = EmailAgentService()
    return _email_agent_service
