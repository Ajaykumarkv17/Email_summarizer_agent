"""Property-based tests for PriorityClassifier.

Feature: personalized-email-agent
Property 9: Priority Classification Validity
Property 10: Priority Factor Influence
Property 11: Priority Learning
Validates: Requirements 4.1, 4.2, 4.3, 4.5
"""

import sys
from datetime import datetime
from typing import Any
from unittest.mock import MagicMock

# Mock strands module before importing agent modules
mock_strands = MagicMock()
mock_strands.tool = lambda f: f  # Make @tool a pass-through decorator
mock_strands.Agent = MagicMock()
mock_strands.models = MagicMock()
mock_strands.models.bedrock = MagicMock()
mock_strands.models.bedrock.BedrockModel = MagicMock()
sys.modules["strands"] = mock_strands
sys.modules["strands.models"] = mock_strands.models
sys.modules["strands.models.bedrock"] = mock_strands.models.bedrock

from hypothesis import given, settings, strategies as st

from app.agent.priority_classifier import (
    ClassificationResult,
    PriorityClassifier,
    PriorityFactors,
    get_priority_classifier,
)
from app.models import Email, EmailMetadata, PriorityLevel, UserPreferences


# Custom strategies for generating valid email data
@st.composite
def email_metadata_strategy(draw: st.DrawFn) -> EmailMetadata:
    """Generate valid EmailMetadata objects."""
    return EmailMetadata(
        message_id=draw(st.text(
            min_size=1,
            max_size=50,
            alphabet=st.characters(
                whitelist_categories=("Lu", "Ll", "Nd"),
                whitelist_characters="_-"
            )
        )),
        thread_id=draw(st.text(
            min_size=1,
            max_size=50,
            alphabet=st.characters(
                whitelist_categories=("Lu", "Ll", "Nd"),
                whitelist_characters="_-"
            )
        )),
        sender=draw(st.emails()),
        sender_name=draw(st.text(max_size=100)),
        recipients=draw(st.lists(st.emails(), max_size=5)),
        subject=draw(st.text(min_size=1, max_size=200)),
        date=draw(st.datetimes(
            min_value=datetime(2020, 1, 1),
            max_value=datetime(2030, 1, 1)
        )),
        labels=draw(st.lists(
            st.sampled_from(["INBOX", "IMPORTANT", "STARRED", "UNREAD"]),
            max_size=4
        )),
        snippet=draw(st.text(max_size=200)),
        has_attachments=draw(st.booleans()),
    )


@st.composite
def email_strategy(draw: st.DrawFn) -> Email:
    """Generate valid Email objects."""
    return Email(
        metadata=draw(email_metadata_strategy()),
        body_plain=draw(st.text(min_size=1, max_size=2000)),
        body_html=draw(st.one_of(st.none(), st.text(max_size=2000))),
        attachments=draw(st.lists(
            st.fixed_dictionaries({
                "filename": st.text(min_size=1, max_size=50),
                "mime_type": st.sampled_from(["application/pdf", "image/png", "text/plain"]),
            }),
            max_size=3
        )),
    )


@st.composite
def user_preferences_strategy(draw: st.DrawFn) -> UserPreferences:
    """Generate valid UserPreferences objects."""
    return UserPreferences(
        user_id=draw(st.text(
            min_size=1,
            max_size=50,
            alphabet=st.characters(
                whitelist_categories=("Lu", "Ll", "Nd"),
                whitelist_characters="_-"
            )
        )),
        important_senders=draw(st.lists(st.emails(), max_size=5)),
        priority_keywords=draw(st.lists(
            st.text(min_size=1, max_size=20),
            max_size=10
        )),
        sender_weights=draw(st.dictionaries(
            st.emails(),
            st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False),
            max_size=5
        )),
        response_preferences=draw(st.dictionaries(
            st.emails(),
            st.text(min_size=1, max_size=20),
            max_size=5
        )),
        default_priority=draw(st.sampled_from(list(PriorityLevel))),
    )


class TestPriorityClassificationValidity:
    """Property tests for priority classification validity.

    Property 9: Priority Classification Validity
    Validates: Requirements 4.1

    For any email classified by the Priority_Classifier, the assigned priority
    SHALL be exactly one of: "critical", "high", "medium", "low".
    """

    @settings(max_examples=100, deadline=None)
    @given(email_strategy())
    def test_classification_returns_valid_priority_level(self, email: Email) -> None:
        """For any valid email, classification returns a valid PriorityLevel."""
        classifier = PriorityClassifier()
        result = classifier.classify(email)

        # Verify priority is exactly one of the valid levels
        assert result.priority in list(PriorityLevel)
        assert result.priority.value in ["critical", "high", "medium", "low"]

    @settings(max_examples=100, deadline=None)
    @given(email_strategy(), user_preferences_strategy())
    def test_classification_with_preferences_returns_valid_priority(
        self, email: Email, preferences: UserPreferences
    ) -> None:
        """For any email with preferences, classification returns valid priority."""
        classifier = PriorityClassifier()
        result = classifier.classify(email, preferences)

        # Verify priority is exactly one of the valid levels
        assert result.priority in list(PriorityLevel)
        assert result.priority.value in ["critical", "high", "medium", "low"]

    @settings(max_examples=100, deadline=None)
    @given(email_strategy())
    def test_classification_score_is_bounded(self, email: Email) -> None:
        """For any email, classification score is between 0.0 and 1.0."""
        classifier = PriorityClassifier()
        result = classifier.classify(email)

        assert 0.0 <= result.score <= 1.0

    @settings(max_examples=100, deadline=None)
    @given(email_strategy())
    def test_classification_confidence_is_bounded(self, email: Email) -> None:
        """For any email, classification confidence is between 0.0 and 1.0."""
        classifier = PriorityClassifier()
        result = classifier.classify(email)

        assert 0.0 <= result.confidence <= 1.0

    @settings(max_examples=100, deadline=None)
    @given(email_strategy())
    def test_classification_returns_complete_result(self, email: Email) -> None:
        """For any email, classification returns all required fields."""
        classifier = PriorityClassifier()
        result = classifier.classify(email)

        # Verify result is a ClassificationResult
        assert isinstance(result, ClassificationResult)

        # Verify all fields are present
        assert result.priority is not None
        assert result.score is not None
        assert result.factors is not None
        assert result.confidence is not None
        assert result.reasoning is not None

        # Verify factors are complete
        assert isinstance(result.factors, PriorityFactors)
        assert 0.0 <= result.factors.sender_importance <= 1.0
        assert 0.0 <= result.factors.subject_urgency <= 1.0
        assert 0.0 <= result.factors.content_urgency <= 1.0
        assert isinstance(result.factors.has_deadline, bool)
        assert 0.0 <= result.factors.historical_response_rate <= 1.0

        # Verify reasoning is non-empty
        assert len(result.reasoning) >= 1

    @settings(max_examples=100, deadline=None)
    @given(email_strategy())
    def test_singleton_classifier_returns_valid_priority(self, email: Email) -> None:
        """Singleton classifier returns valid priority for any email."""
        classifier = get_priority_classifier()
        result = classifier.classify(email)

        assert result.priority in list(PriorityLevel)


class TestPriorityFactorInfluence:
    """Property tests for priority factor influence.

    Property 10: Priority Factor Influence
    Validates: Requirements 4.2, 4.5

    For any email, adding a deadline within 24 hours SHALL result in equal or
    higher priority compared to the same email without a deadline.
    """

    @settings(max_examples=100, deadline=None)
    @given(email_strategy())
    def test_deadline_within_24h_increases_priority(self, email: Email) -> None:
        """Adding a deadline within 24 hours increases or maintains priority."""
        classifier = PriorityClassifier()

        # Classify original email
        original_result = classifier.classify(email)

        # Create email with urgent deadline in subject
        email_with_deadline = Email(
            metadata=EmailMetadata(
                message_id=email.metadata.message_id,
                thread_id=email.metadata.thread_id,
                sender=email.metadata.sender,
                sender_name=email.metadata.sender_name,
                recipients=email.metadata.recipients,
                subject=f"URGENT: {email.metadata.subject} - deadline today",
                date=email.metadata.date,
                labels=email.metadata.labels,
                snippet=email.metadata.snippet,
                has_attachments=email.metadata.has_attachments,
            ),
            body_plain=f"{email.body_plain}\n\nPlease complete this by end of day today.",
            body_html=email.body_html,
            attachments=email.attachments,
        )

        deadline_result = classifier.classify(email_with_deadline)

        # Priority score should be equal or higher with deadline
        assert deadline_result.score >= original_result.score

        # Priority level should be equal or higher
        priority_order = {
            PriorityLevel.LOW: 0,
            PriorityLevel.MEDIUM: 1,
            PriorityLevel.HIGH: 2,
            PriorityLevel.CRITICAL: 3,
        }
        assert priority_order[deadline_result.priority] >= priority_order[original_result.priority]

    @settings(max_examples=100, deadline=None)
    @given(email_strategy())
    def test_important_sender_increases_priority(self, email: Email) -> None:
        """Emails from important senders have higher or equal priority."""
        classifier = PriorityClassifier()

        # Classify without preferences
        result_no_prefs = classifier.classify(email)

        # Classify with sender marked as important
        preferences = UserPreferences(
            user_id="test_user",
            important_senders=[email.metadata.sender],
        )
        result_with_prefs = classifier.classify(email, preferences)

        # Priority score should be equal or higher for important sender
        assert result_with_prefs.score >= result_no_prefs.score

    @settings(max_examples=100, deadline=None)
    @given(email_strategy())
    def test_high_sender_weight_increases_priority(self, email: Email) -> None:
        """Emails from high-weight senders have higher priority."""
        classifier = PriorityClassifier()

        # Classify with low sender weight
        low_weight_prefs = UserPreferences(
            user_id="test_user",
            sender_weights={email.metadata.sender: 0.1},
        )
        result_low = classifier.classify(email, low_weight_prefs)

        # Classify with high sender weight
        high_weight_prefs = UserPreferences(
            user_id="test_user",
            sender_weights={email.metadata.sender: 0.9},
        )
        result_high = classifier.classify(email, high_weight_prefs)

        # High weight should result in higher or equal score
        assert result_high.score >= result_low.score

    @settings(max_examples=50, deadline=None)
    @given(email_strategy())
    def test_urgency_keywords_increase_priority(self, email: Email) -> None:
        """Emails with urgency keywords have higher priority."""
        classifier = PriorityClassifier()

        # Classify original email
        original_result = classifier.classify(email)

        # Create email with urgency keywords
        urgent_email = Email(
            metadata=EmailMetadata(
                message_id=email.metadata.message_id,
                thread_id=email.metadata.thread_id,
                sender=email.metadata.sender,
                sender_name=email.metadata.sender_name,
                recipients=email.metadata.recipients,
                subject=f"URGENT CRITICAL: {email.metadata.subject}",
                date=email.metadata.date,
                labels=email.metadata.labels,
                snippet=email.metadata.snippet,
                has_attachments=email.metadata.has_attachments,
            ),
            body_plain=f"URGENT: This is critical and requires immediate action. {email.body_plain}",
            body_html=email.body_html,
            attachments=email.attachments,
        )

        urgent_result = classifier.classify(urgent_email)

        # Urgent email should have higher or equal score
        assert urgent_result.score >= original_result.score

    @settings(max_examples=50, deadline=None)
    @given(
        st.sampled_from(["today", "tomorrow", "by end of day", "within 24 hours"]),
        email_strategy(),
    )
    def test_various_deadline_formats_detected(
        self, deadline_text: str, email: Email
    ) -> None:
        """Various deadline formats are detected and increase priority."""
        classifier = PriorityClassifier()

        # Create email with deadline
        email_with_deadline = Email(
            metadata=EmailMetadata(
                message_id=email.metadata.message_id,
                thread_id=email.metadata.thread_id,
                sender=email.metadata.sender,
                sender_name=email.metadata.sender_name,
                recipients=email.metadata.recipients,
                subject=f"Task due {deadline_text}",
                date=email.metadata.date,
                labels=email.metadata.labels,
                snippet=email.metadata.snippet,
                has_attachments=email.metadata.has_attachments,
            ),
            body_plain=f"Please complete this {deadline_text}. {email.body_plain}",
            body_html=email.body_html,
            attachments=email.attachments,
        )

        result = classifier.classify(email_with_deadline)

        # Deadline should be detected
        assert result.factors.has_deadline is True


class TestPriorityLearning:
    """Property tests for priority learning from feedback.

    Property 11: Priority Learning
    Validates: Requirements 4.3

    For any user feedback on email priority, subsequent classifications of
    similar emails (same sender) SHALL trend toward the user-assigned priority.
    """

    @settings(max_examples=100, deadline=None)
    @given(
        email_strategy(),
        st.sampled_from(list(PriorityLevel)),
    )
    def test_learn_from_feedback_updates_sender_weight(
        self, email: Email, user_priority: PriorityLevel
    ) -> None:
        """Learning from feedback updates sender weight appropriately."""
        import asyncio

        classifier = PriorityClassifier()

        # Initial preferences with neutral weight
        initial_prefs = UserPreferences(
            user_id="test_user",
            sender_weights={email.metadata.sender: 0.5},
        )

        # Learn from feedback
        updated_prefs = asyncio.get_event_loop().run_until_complete(
            classifier.learn_from_feedback(email, user_priority, initial_prefs)
        )

        # Verify sender weight was updated
        assert email.metadata.sender in updated_prefs.sender_weights

        # Verify weight moved toward target
        new_weight = updated_prefs.sender_weights[email.metadata.sender]
        assert 0.0 <= new_weight <= 1.0

        # Weight should move toward priority-based target
        if user_priority == PriorityLevel.CRITICAL:
            assert new_weight >= 0.5  # Should increase toward 1.0
        elif user_priority == PriorityLevel.HIGH:
            assert new_weight >= 0.45  # Should increase toward 0.75
        elif user_priority == PriorityLevel.LOW:
            assert new_weight <= 0.55  # Should decrease toward 0.25

    @settings(max_examples=50, deadline=None)
    @given(email_strategy())
    def test_repeated_feedback_converges_to_target(self, email: Email) -> None:
        """Repeated feedback causes weight to converge toward target."""
        import asyncio

        classifier = PriorityClassifier()

        # Start with neutral weight
        prefs = UserPreferences(
            user_id="test_user",
            sender_weights={email.metadata.sender: 0.5},
        )

        # Apply feedback multiple times for HIGH priority
        for _ in range(5):
            prefs = asyncio.get_event_loop().run_until_complete(
                classifier.learn_from_feedback(email, PriorityLevel.HIGH, prefs)
            )

        # Weight should have moved significantly toward 0.75 (HIGH target)
        final_weight = prefs.sender_weights[email.metadata.sender]
        assert final_weight > 0.6  # Should be closer to 0.75 than 0.5

    @settings(max_examples=50, deadline=None)
    @given(email_strategy())
    def test_feedback_preserves_other_preferences(self, email: Email) -> None:
        """Learning from feedback preserves other user preferences."""
        import asyncio

        classifier = PriorityClassifier()

        # Initial preferences with various settings
        initial_prefs = UserPreferences(
            user_id="test_user",
            important_senders=["important@example.com"],
            priority_keywords=["urgent", "critical"],
            sender_weights={"other@example.com": 0.8},
            response_preferences={"boss@example.com": "immediate"},
            default_priority=PriorityLevel.MEDIUM,
        )

        # Learn from feedback
        updated_prefs = asyncio.get_event_loop().run_until_complete(
            classifier.learn_from_feedback(email, PriorityLevel.HIGH, initial_prefs)
        )

        # Verify other preferences are preserved
        assert updated_prefs.important_senders == initial_prefs.important_senders
        assert updated_prefs.priority_keywords == initial_prefs.priority_keywords
        assert updated_prefs.response_preferences == initial_prefs.response_preferences
        assert updated_prefs.default_priority == initial_prefs.default_priority
        assert updated_prefs.user_id == initial_prefs.user_id

        # Other sender weights should be preserved
        assert "other@example.com" in updated_prefs.sender_weights
        assert updated_prefs.sender_weights["other@example.com"] == 0.8

    @settings(max_examples=50, deadline=None)
    @given(
        email_strategy(),
        st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False),
        st.sampled_from(list(PriorityLevel)),
    )
    def test_feedback_weight_stays_bounded(
        self, email: Email, initial_weight: float, user_priority: PriorityLevel
    ) -> None:
        """Sender weight stays within [0.0, 1.0] after feedback."""
        import asyncio

        classifier = PriorityClassifier()

        prefs = UserPreferences(
            user_id="test_user",
            sender_weights={email.metadata.sender: initial_weight},
        )

        updated_prefs = asyncio.get_event_loop().run_until_complete(
            classifier.learn_from_feedback(email, user_priority, prefs)
        )

        new_weight = updated_prefs.sender_weights[email.metadata.sender]
        assert 0.0 <= new_weight <= 1.0

    @settings(max_examples=50, deadline=None)
    @given(email_strategy())
    def test_learned_weight_affects_future_classification(self, email: Email) -> None:
        """Learned sender weight affects future classification scores."""
        import asyncio

        classifier = PriorityClassifier()

        # Initial classification with neutral weight
        neutral_prefs = UserPreferences(
            user_id="test_user",
            sender_weights={email.metadata.sender: 0.5},
        )
        neutral_result = classifier.classify(email, neutral_prefs)

        # Learn that this sender is HIGH priority
        updated_prefs = asyncio.get_event_loop().run_until_complete(
            classifier.learn_from_feedback(email, PriorityLevel.HIGH, neutral_prefs)
        )

        # Classify again with updated preferences
        updated_result = classifier.classify(email, updated_prefs)

        # Score should be higher or equal after learning HIGH priority
        assert updated_result.score >= neutral_result.score
