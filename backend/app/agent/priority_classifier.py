"""Priority Classifier for email prioritization.

This module implements the PriorityClassifier class that classifies emails
by importance level using factor-based scoring, sender importance calculation,
and deadline detection.

Requirements: 4.1, 4.2, 4.3, 4.5
"""

import logging
import re
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Optional

from app.models import Email, PriorityLevel, UserPreferences

logger = logging.getLogger(__name__)


@dataclass
class PriorityFactors:
    """Factors used in priority classification."""

    sender_importance: float  # 0.0 to 1.0
    subject_urgency: float  # 0.0 to 1.0
    content_urgency: float  # 0.0 to 1.0
    has_deadline: bool
    deadline_proximity: Optional[int]  # days until deadline, None if no deadline
    historical_response_rate: float  # 0.0 to 1.0


@dataclass
class ClassificationResult:
    """Result of priority classification."""

    priority: PriorityLevel
    score: float
    factors: PriorityFactors
    confidence: float
    reasoning: list[str]


# Default weights for priority factors
DEFAULT_WEIGHTS = {
    "sender_importance": 0.25,
    "subject_urgency": 0.20,
    "content_urgency": 0.30,
    "deadline_factor": 0.25,
}

# Urgency keywords for detection
URGENCY_KEYWORDS = [
    "urgent", "asap", "immediately", "critical", "emergency",
    "deadline", "time-sensitive", "priority", "important",
    "action required", "respond", "attention", "crucial",
]

# Deadline patterns for detection
DEADLINE_PATTERNS = [
    r"by\s+(today|tomorrow|monday|tuesday|wednesday|thursday|friday|saturday|sunday)",
    r"due\s+(today|tomorrow|\d{1,2}[/-]\d{1,2})",
    r"deadline[:\s]+(\d{1,2}[/-]\d{1,2}|\w+day)",
    r"(by|before)\s+(end\s+of\s+day|eod|cob|close\s+of\s+business)",
    r"within\s+(\d+)\s+(hour|day|week)s?",
    r"by\s+(\d{1,2}[/-]\d{1,2}[/-]?\d{0,4})",
    r"(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})",
]


class PriorityClassifier:
    """Classifier for email priority based on multiple factors.

    This classifier uses a weighted scoring system considering:
    - Sender importance (from user preferences and learned weights)
    - Subject line urgency indicators
    - Content urgency indicators
    - Deadline detection and proximity
    - Historical response patterns

    Requirements: 4.1, 4.2, 4.3, 4.5
    """

    def __init__(
        self,
        weights: Optional[dict[str, float]] = None,
    ):
        """Initialize the PriorityClassifier.

        Args:
            weights: Custom weights for priority factors. Uses defaults if not provided.
        """
        self.weights = weights or DEFAULT_WEIGHTS.copy()
        logger.info("PriorityClassifier initialized with weights: %s", self.weights)

    def classify(
        self,
        email: Email,
        user_preferences: Optional[UserPreferences] = None,
    ) -> ClassificationResult:
        """Classify email priority based on multiple factors.

        Args:
            email: Email object to classify
            user_preferences: Optional user preferences for personalization

        Returns:
            ClassificationResult with priority level, score, and factors

        Requirements: 4.1, 4.2, 4.5
        """
        logger.info("Classifying email %s", email.metadata.message_id)

        # Calculate individual factors
        factors = self._calculate_factors(email, user_preferences)

        # Calculate weighted score
        score = self._calculate_score(factors)

        # Determine priority level from score
        priority = self._score_to_priority(score)

        # Calculate confidence based on factor clarity
        confidence = self._calculate_confidence(factors)

        # Generate reasoning
        reasoning = self._generate_reasoning(factors, priority)

        result = ClassificationResult(
            priority=priority,
            score=score,
            factors=factors,
            confidence=confidence,
            reasoning=reasoning,
        )

        logger.info(
            "Email %s classified as %s (score: %.2f, confidence: %.2f)",
            email.metadata.message_id,
            priority.value,
            score,
            confidence,
        )

        return result

    def _calculate_factors(
        self,
        email: Email,
        user_preferences: Optional[UserPreferences],
    ) -> PriorityFactors:
        """Calculate all priority factors for an email.

        Args:
            email: Email to analyze
            user_preferences: User preferences for sender importance

        Returns:
            PriorityFactors with all calculated values
        """
        sender_importance = self._calculate_sender_importance(
            email.metadata.sender, user_preferences
        )
        subject_urgency = self._calculate_urgency_score(email.metadata.subject)
        content_urgency = self._calculate_urgency_score(email.body_plain)

        has_deadline, deadline_proximity = self._detect_deadline(
            email.metadata.subject, email.body_plain
        )

        # Historical response rate defaults to 0.5 if no data
        historical_response_rate = 0.5
        if user_preferences and user_preferences.response_preferences:
            sender = email.metadata.sender
            if sender in user_preferences.response_preferences:
                try:
                    historical_response_rate = float(
                        user_preferences.response_preferences.get(sender, 0.5)
                    )
                except (ValueError, TypeError):
                    historical_response_rate = 0.5

        return PriorityFactors(
            sender_importance=sender_importance,
            subject_urgency=subject_urgency,
            content_urgency=content_urgency,
            has_deadline=has_deadline,
            deadline_proximity=deadline_proximity,
            historical_response_rate=historical_response_rate,
        )

    def _calculate_sender_importance(
        self,
        sender: str,
        user_preferences: Optional[UserPreferences],
    ) -> float:
        """Calculate sender importance score.

        Args:
            sender: Sender email address
            user_preferences: User preferences with sender weights

        Returns:
            Importance score from 0.0 to 1.0

        Requirements: 4.2
        """
        if not user_preferences:
            return 0.5  # Default neutral importance

        # Check if sender is in important senders list
        if sender in user_preferences.important_senders:
            return 0.9

        # Check learned sender weights
        if sender in user_preferences.sender_weights:
            weight = user_preferences.sender_weights[sender]
            # Ensure weight is in valid range
            return max(0.0, min(1.0, weight))

        # Default importance for unknown senders
        return 0.5

    def _calculate_urgency_score(self, text: str) -> float:
        """Calculate urgency score from text content.

        Args:
            text: Text to analyze for urgency indicators

        Returns:
            Urgency score from 0.0 to 1.0

        Requirements: 4.2
        """
        if not text:
            return 0.0

        text_lower = text.lower()
        matches = sum(1 for keyword in URGENCY_KEYWORDS if keyword in text_lower)

        # Normalize score (max out at 1.0 with 3+ matches)
        return min(1.0, matches / 3.0)

    def _detect_deadline(
        self, subject: str, body: str
    ) -> tuple[bool, Optional[int]]:
        """Detect deadline mentions and calculate proximity.

        Args:
            subject: Email subject line
            body: Email body content

        Returns:
            Tuple of (has_deadline, days_until_deadline)

        Requirements: 4.5
        """
        combined_text = f"{subject} {body}".lower()

        for pattern in DEADLINE_PATTERNS:
            match = re.search(pattern, combined_text, re.IGNORECASE)
            if match:
                proximity = self._parse_deadline_proximity(match.group(0))
                return True, proximity

        return False, None

    def _parse_deadline_proximity(self, deadline_text: str) -> Optional[int]:
        """Parse deadline text to determine days until deadline.

        Args:
            deadline_text: Matched deadline text

        Returns:
            Days until deadline, or None if cannot be determined
        """
        deadline_lower = deadline_text.lower()

        # Check for immediate deadlines
        if any(word in deadline_lower for word in ["today", "eod", "cob", "end of day"]):
            return 0

        if "tomorrow" in deadline_lower:
            return 1

        # Check for "within X days/hours"
        within_match = re.search(r"within\s+(\d+)\s+(hour|day|week)s?", deadline_lower)
        if within_match:
            amount = int(within_match.group(1))
            unit = within_match.group(2)
            if unit == "hour":
                return 0 if amount <= 24 else 1
            elif unit == "day":
                return amount
            elif unit == "week":
                return amount * 7

        # Check for day names
        days = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
        for i, day in enumerate(days):
            if day in deadline_lower:
                today = datetime.now().weekday()
                target = i
                days_until = (target - today) % 7
                return days_until if days_until > 0 else 7

        # Default to 7 days if deadline detected but proximity unclear
        return 7

    def _calculate_score(self, factors: PriorityFactors) -> float:
        """Calculate weighted priority score from factors.

        Args:
            factors: Calculated priority factors

        Returns:
            Priority score from 0.0 to 1.0
        """
        score = 0.0

        # Sender importance contribution
        score += factors.sender_importance * self.weights["sender_importance"]

        # Subject urgency contribution
        score += factors.subject_urgency * self.weights["subject_urgency"]

        # Content urgency contribution
        score += factors.content_urgency * self.weights["content_urgency"]

        # Deadline factor contribution
        deadline_score = 0.0
        if factors.has_deadline:
            if factors.deadline_proximity is not None:
                if factors.deadline_proximity <= 1:
                    deadline_score = 1.0  # Today or tomorrow
                elif factors.deadline_proximity <= 3:
                    deadline_score = 0.8  # Within 3 days
                elif factors.deadline_proximity <= 7:
                    deadline_score = 0.5  # Within a week
                else:
                    deadline_score = 0.3  # More than a week
            else:
                deadline_score = 0.5  # Deadline detected but proximity unknown

        score += deadline_score * self.weights["deadline_factor"]

        return min(1.0, score)

    def _score_to_priority(self, score: float) -> PriorityLevel:
        """Convert numeric score to priority level.

        Args:
            score: Priority score from 0.0 to 1.0

        Returns:
            PriorityLevel enum value

        Requirements: 4.1
        """
        if score >= 0.75:
            return PriorityLevel.CRITICAL
        elif score >= 0.5:
            return PriorityLevel.HIGH
        elif score >= 0.25:
            return PriorityLevel.MEDIUM
        else:
            return PriorityLevel.LOW

    def _calculate_confidence(self, factors: PriorityFactors) -> float:
        """Calculate confidence in the classification.

        Args:
            factors: Calculated priority factors

        Returns:
            Confidence score from 0.0 to 1.0
        """
        # Base confidence
        confidence = 0.5

        # Increase confidence with clear signals
        if factors.sender_importance >= 0.8 or factors.sender_importance <= 0.2:
            confidence += 0.15  # Clear sender signal

        if factors.subject_urgency >= 0.7 or factors.content_urgency >= 0.7:
            confidence += 0.15  # Clear urgency signal

        if factors.has_deadline:
            confidence += 0.1  # Deadline provides clarity

        if factors.historical_response_rate >= 0.8 or factors.historical_response_rate <= 0.2:
            confidence += 0.1  # Clear historical pattern

        return min(1.0, confidence)

    def _generate_reasoning(
        self, factors: PriorityFactors, priority: PriorityLevel
    ) -> list[str]:
        """Generate human-readable reasoning for classification.

        Args:
            factors: Calculated priority factors
            priority: Assigned priority level

        Returns:
            List of reasoning strings
        """
        reasoning = []

        if factors.sender_importance >= 0.8:
            reasoning.append("Sender is marked as important")
        elif factors.sender_importance <= 0.2:
            reasoning.append("Sender has low importance weight")

        if factors.subject_urgency >= 0.5:
            reasoning.append("Subject contains urgency indicators")

        if factors.content_urgency >= 0.5:
            reasoning.append("Content contains urgency indicators")

        if factors.has_deadline:
            if factors.deadline_proximity is not None:
                if factors.deadline_proximity <= 1:
                    reasoning.append("Deadline is today or tomorrow")
                elif factors.deadline_proximity <= 3:
                    reasoning.append("Deadline within 3 days")
                elif factors.deadline_proximity <= 7:
                    reasoning.append("Deadline within a week")
                else:
                    reasoning.append("Deadline detected (more than a week away)")
            else:
                reasoning.append("Deadline mentioned in email")

        if not reasoning:
            reasoning.append(f"Default classification based on overall score")

        return reasoning

    async def learn_from_feedback(
        self,
        email: Email,
        user_assigned_priority: PriorityLevel,
        user_preferences: UserPreferences,
    ) -> UserPreferences:
        """Learn from user feedback to improve future classifications.

        Updates sender weights based on user corrections to priority.

        Args:
            email: Email that was reclassified
            user_assigned_priority: Priority level assigned by user
            user_preferences: Current user preferences

        Returns:
            Updated UserPreferences with adjusted sender weights

        Requirements: 4.3
        """
        sender = email.metadata.sender
        logger.info(
            "Learning from feedback: email %s, sender %s, user priority %s",
            email.metadata.message_id,
            sender,
            user_assigned_priority.value,
        )

        # Get current sender weight (default 0.5)
        current_weight = user_preferences.sender_weights.get(sender, 0.5)

        # Calculate target weight based on user-assigned priority
        target_weight = self._priority_to_weight(user_assigned_priority)

        # Apply learning rate for gradual adjustment
        learning_rate = 0.2
        new_weight = current_weight + learning_rate * (target_weight - current_weight)

        # Clamp to valid range
        new_weight = max(0.0, min(1.0, new_weight))

        # Update sender weights
        updated_weights = user_preferences.sender_weights.copy()
        updated_weights[sender] = new_weight

        logger.info(
            "Updated sender weight for %s: %.2f -> %.2f",
            sender,
            current_weight,
            new_weight,
        )

        # Return updated preferences
        return UserPreferences(
            user_id=user_preferences.user_id,
            important_senders=user_preferences.important_senders,
            priority_keywords=user_preferences.priority_keywords,
            sender_weights=updated_weights,
            response_preferences=user_preferences.response_preferences,
            default_priority=user_preferences.default_priority,
            created_at=user_preferences.created_at,
            updated_at=datetime.utcnow(),
        )

    def _priority_to_weight(self, priority: PriorityLevel) -> float:
        """Convert priority level to target sender weight.

        Args:
            priority: Priority level

        Returns:
            Target weight value
        """
        weight_map = {
            PriorityLevel.CRITICAL: 1.0,
            PriorityLevel.HIGH: 0.75,
            PriorityLevel.MEDIUM: 0.5,
            PriorityLevel.LOW: 0.25,
        }
        return weight_map.get(priority, 0.5)


# Singleton instance
_priority_classifier: Optional[PriorityClassifier] = None


def get_priority_classifier() -> PriorityClassifier:
    """Get or create the singleton PriorityClassifier instance."""
    global _priority_classifier
    if _priority_classifier is None:
        _priority_classifier = PriorityClassifier()
    return _priority_classifier
