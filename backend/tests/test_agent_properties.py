"""Property-based tests for email agent.

Feature: personalized-email-agent
Property 7: Email Analysis Completeness
Validates: Requirements 3.1, 3.2, 3.3, 3.4
"""

from datetime import datetime
from typing import Any
from unittest.mock import MagicMock, patch
import sys

# Mock strands module before importing email_agent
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

from app.models.enums import (
    ActionType,
    EmailCategory,
    PriorityLevel,
    SentimentType,
)

# Now import the agent module (with mocked strands)
from app.agent.email_agent import (
    analyze_email,
    classify_priority,
    generate_recommendation,
    _extract_topics,
    _detect_sentiment,
    _check_urgency,
    _requires_response,
    _categorize_email,
)


# Custom strategies for generating valid email data
@st.composite
def email_id_strategy(draw: st.DrawFn) -> str:
    """Generate valid email IDs."""
    return draw(st.text(
        min_size=1,
        max_size=50,
        alphabet=st.characters(
            whitelist_categories=("Lu", "Ll", "Nd"),
            whitelist_characters="_-"
        )
    ))


@st.composite
def email_sender_strategy(draw: st.DrawFn) -> str:
    """Generate valid email sender addresses."""
    return draw(st.emails())


@st.composite
def email_subject_strategy(draw: st.DrawFn) -> str:
    """Generate valid email subjects."""
    return draw(st.text(min_size=1, max_size=200))


@st.composite
def email_body_strategy(draw: st.DrawFn) -> str:
    """Generate valid email body content."""
    return draw(st.text(min_size=1, max_size=2000))


@st.composite
def received_at_strategy(draw: st.DrawFn) -> str:
    """Generate valid ISO format timestamps."""
    dt = draw(st.datetimes(
        min_value=datetime(2020, 1, 1),
        max_value=datetime(2030, 1, 1)
    ))
    return dt.isoformat()


@st.composite
def email_data_strategy(draw: st.DrawFn) -> dict[str, Any]:
    """Generate complete email data for testing."""
    return {
        "email_id": draw(email_id_strategy()),
        "sender": draw(email_sender_strategy()),
        "subject": draw(email_subject_strategy()),
        "body": draw(email_body_strategy()),
        "received_at": draw(received_at_strategy()),
    }


class TestEmailAnalysisCompleteness:
    """Property tests for email analysis completeness.

    Property 7: Email Analysis Completeness
    Validates: Requirements 3.1, 3.2, 3.3, 3.4

    For any valid email input, the analysis must:
    - Return all required fields (summary, classification, recommendation)
    - Have valid priority level from the defined enum
    - Have confidence score between 0 and 1
    - Have at least one suggested action
    - Have at least one recommendation text
    """

    @settings(max_examples=100, deadline=None)
    @given(email_data_strategy())
    def test_analyze_email_returns_all_required_fields(
        self, email_data: dict[str, Any]
    ) -> None:
        """For any valid email, analyze_email returns all required fields."""
        result = analyze_email(
            email_id=email_data["email_id"],
            sender=email_data["sender"],
            subject=email_data["subject"],
            body=email_data["body"],
            received_at=email_data["received_at"],
        )

        # Verify all required fields are present
        assert "email_id" in result
        assert "sender" in result
        assert "subject" in result
        assert "summary" in result
        assert "topics" in result
        assert "sentiment" in result
        assert "is_urgent" in result
        assert "requires_response" in result
        assert "received_at" in result

        # Verify field types
        assert isinstance(result["email_id"], str)
        assert isinstance(result["summary"], str)
        assert isinstance(result["topics"], list)
        assert isinstance(result["sentiment"], str)
        assert isinstance(result["is_urgent"], bool)
        assert isinstance(result["requires_response"], bool)

    @settings(max_examples=100, deadline=None)
    @given(email_data_strategy())
    def test_classify_priority_returns_valid_priority(
        self, email_data: dict[str, Any]
    ) -> None:
        """For any valid email, classify_priority returns a valid priority level."""
        result = classify_priority(
            email_id=email_data["email_id"],
            sender=email_data["sender"],
            subject=email_data["subject"],
            body=email_data["body"],
            is_urgent=False,
            sender_importance="normal",
        )

        # Verify priority level is valid
        assert result["priority_level"] in [p.value for p in PriorityLevel]

        # Verify confidence is between 0 and 1
        assert 0.0 <= result["confidence"] <= 1.0

        # Verify priority score is between 0 and 1
        assert 0.0 <= result["priority_score"] <= 1.0

        # Verify factors is a list
        assert isinstance(result["factors"], list)

    @settings(max_examples=100, deadline=None)
    @given(email_data_strategy())
    def test_generate_recommendation_returns_valid_actions(
        self, email_data: dict[str, Any]
    ) -> None:
        """For any valid email, generate_recommendation returns valid actions."""
        result = generate_recommendation(
            email_id=email_data["email_id"],
            sender=email_data["sender"],
            subject=email_data["subject"],
            body=email_data["body"],
            priority_level=PriorityLevel.MEDIUM.value,
            requires_response=False,
            user_preferences=None,
        )

        # Verify at least one suggested action
        assert len(result["suggested_actions"]) >= 1

        # Verify all actions are valid
        valid_actions = [a.value for a in ActionType]
        for action in result["suggested_actions"]:
            assert action in valid_actions

        # Verify at least one recommendation text
        assert len(result["recommendations"]) >= 1

        # Verify category is valid
        assert result["category"] in [c.value for c in EmailCategory]

        # Verify estimated time is non-negative
        assert result["estimated_time_minutes"] >= 0

    @settings(max_examples=100, deadline=None)
    @given(email_data_strategy())
    def test_analysis_sentiment_is_valid(self, email_data: dict[str, Any]) -> None:
        """For any valid email, detected sentiment is a valid SentimentType."""
        result = analyze_email(
            email_id=email_data["email_id"],
            sender=email_data["sender"],
            subject=email_data["subject"],
            body=email_data["body"],
            received_at=email_data["received_at"],
        )

        valid_sentiments = [s.value for s in SentimentType]
        assert result["sentiment"] in valid_sentiments

    @settings(max_examples=100, deadline=None)
    @given(email_data_strategy())
    def test_analysis_topics_is_non_empty(self, email_data: dict[str, Any]) -> None:
        """For any valid email, at least one topic is detected."""
        result = analyze_email(
            email_id=email_data["email_id"],
            sender=email_data["sender"],
            subject=email_data["subject"],
            body=email_data["body"],
            received_at=email_data["received_at"],
        )

        assert len(result["topics"]) >= 1

    @settings(max_examples=100, deadline=None)
    @given(email_data_strategy())
    def test_summary_length_is_bounded(self, email_data: dict[str, Any]) -> None:
        """For any valid email, summary length is bounded (max 200 chars + ellipsis)."""
        result = analyze_email(
            email_id=email_data["email_id"],
            sender=email_data["sender"],
            subject=email_data["subject"],
            body=email_data["body"],
            received_at=email_data["received_at"],
        )

        # Summary should be at most 200 characters (or 203 with ellipsis)
        assert len(result["summary"]) <= 203


class TestEmailAnalysisHelperFunctions:
    """Property tests for helper functions used in email analysis."""

    @settings(max_examples=100, deadline=None)
    @given(st.text(max_size=500), st.text(max_size=1000))
    def test_extract_topics_returns_list(self, subject: str, body: str) -> None:
        """For any text input, _extract_topics returns a non-empty list."""
        topics = _extract_topics(subject, body)
        assert isinstance(topics, list)
        assert len(topics) >= 1

    @settings(max_examples=100, deadline=None)
    @given(st.text(max_size=1000))
    def test_detect_sentiment_returns_valid_sentiment(self, body: str) -> None:
        """For any text input, _detect_sentiment returns a valid sentiment."""
        sentiment = _detect_sentiment(body)
        valid_sentiments = [s.value for s in SentimentType]
        assert sentiment in valid_sentiments

    @settings(max_examples=100, deadline=None)
    @given(st.text(max_size=500), st.text(max_size=1000))
    def test_check_urgency_returns_bool(self, subject: str, body: str) -> None:
        """For any text input, _check_urgency returns a boolean."""
        is_urgent = _check_urgency(subject, body)
        assert isinstance(is_urgent, bool)

    @settings(max_examples=100, deadline=None)
    @given(st.text(max_size=1000))
    def test_requires_response_returns_bool(self, body: str) -> None:
        """For any text input, _requires_response returns a boolean."""
        requires = _requires_response(body)
        assert isinstance(requires, bool)

    @settings(max_examples=100, deadline=None)
    @given(st.emails(), st.text(max_size=500), st.text(max_size=1000))
    def test_categorize_email_returns_valid_category(
        self, sender: str, subject: str, body: str
    ) -> None:
        """For any email input, _categorize_email returns a valid category."""
        category = _categorize_email(sender, subject, body)
        assert category in list(EmailCategory)


class TestUrgencyDetection:
    """Property tests for urgency detection logic."""

    @settings(max_examples=50, deadline=None)
    @given(st.sampled_from([
        "URGENT: Please respond",
        "ASAP - Need your input",
        "Critical issue",
        "Immediate attention required",
        "Emergency meeting",
        "Deadline tomorrow",
        "Time-sensitive request",
        "High priority task",
        "Important update",
    ]))
    def test_urgent_keywords_detected(self, urgent_text: str) -> None:
        """Emails with urgent keywords should be detected as urgent."""
        is_urgent = _check_urgency(urgent_text, "")
        assert is_urgent is True

    @settings(max_examples=50, deadline=None)
    @given(st.sampled_from([
        "Hello, how are you?",
        "Weekly newsletter",
        "FYI - no action needed",
        "Just checking in",
        "Thanks for your help",
    ]))
    def test_non_urgent_emails_not_flagged(self, normal_text: str) -> None:
        """Emails without urgent keywords should not be flagged as urgent."""
        is_urgent = _check_urgency(normal_text, "")
        assert is_urgent is False


class TestPriorityClassification:
    """Property tests for priority classification logic."""

    @settings(max_examples=50, deadline=None)
    @given(email_data_strategy())
    def test_urgent_emails_get_higher_priority(
        self, email_data: dict[str, Any]
    ) -> None:
        """Emails marked as urgent should have higher priority than non-urgent."""
        urgent_result = classify_priority(
            email_id=email_data["email_id"],
            sender=email_data["sender"],
            subject=email_data["subject"],
            body=email_data["body"],
            is_urgent=True,
            sender_importance="normal",
        )

        non_urgent_result = classify_priority(
            email_id=email_data["email_id"],
            sender=email_data["sender"],
            subject=email_data["subject"],
            body=email_data["body"],
            is_urgent=False,
            sender_importance="normal",
        )

        # Urgent emails should have higher or equal priority score
        assert urgent_result["priority_score"] >= non_urgent_result["priority_score"]

    @settings(max_examples=50, deadline=None)
    @given(email_data_strategy())
    def test_high_importance_sender_increases_priority(
        self, email_data: dict[str, Any]
    ) -> None:
        """Emails from high importance senders should have higher priority."""
        high_importance_result = classify_priority(
            email_id=email_data["email_id"],
            sender=email_data["sender"],
            subject=email_data["subject"],
            body=email_data["body"],
            is_urgent=False,
            sender_importance="high",
        )

        normal_importance_result = classify_priority(
            email_id=email_data["email_id"],
            sender=email_data["sender"],
            subject=email_data["subject"],
            body=email_data["body"],
            is_urgent=False,
            sender_importance="normal",
        )

        # High importance sender should have higher or equal priority score
        assert (
            high_importance_result["priority_score"]
            >= normal_importance_result["priority_score"]
        )



# Property 13: Memory Round-Trip Tests
# Validates: Requirements 5.1, 5.2, 5.3, 5.4

from app.agent.memory_hook import (
    ConversationTurn,
    EmailAgentMemoryHook,
    EmailAgentMemoryService,
    MemoryEvent,
    UserPreferenceMemory,
)


class TestMemoryRoundTrip:
    """Property tests for memory round-trip.

    Property 13: Memory Round-Trip
    Validates: Requirements 5.1, 5.2, 5.3, 5.4

    For any valid conversation data:
    - Conversation turns can be serialized and deserialized
    - User preferences maintain integrity through storage
    - Memory events preserve all required fields
    """

    @settings(max_examples=100, deadline=None)
    @given(
        st.text(min_size=1, max_size=50, alphabet=st.characters(
            whitelist_categories=("Lu", "Ll", "Nd"),
            whitelist_characters="_-"
        )),
        st.sampled_from(["user", "assistant"]),
        st.text(min_size=1, max_size=500),
    )
    def test_conversation_turn_round_trip(
        self, user_id: str, role: str, content: str
    ) -> None:
        """For any valid conversation turn, serialization round-trip preserves data."""
        turn = ConversationTurn(role=role, content=content)

        # Serialize to dict and back
        turn_dict = turn.model_dump()
        restored = ConversationTurn.model_validate(turn_dict)

        assert restored.role == turn.role
        assert restored.content == turn.content

    @settings(max_examples=100, deadline=None)
    @given(
        st.text(min_size=1, max_size=50, alphabet=st.characters(
            whitelist_categories=("Lu", "Ll", "Nd"),
            whitelist_characters="_-"
        )),
        st.sampled_from(["user_message", "assistant_message", "system_event"]),
        st.text(min_size=1, max_size=500),
    )
    def test_memory_event_round_trip(
        self, event_id: str, event_type: str, content: str
    ) -> None:
        """For any valid memory event, serialization round-trip preserves data."""
        event = MemoryEvent(
            event_type=event_type,
            content=content,
            metadata={"event_id": event_id},
        )

        # Serialize to dict and back
        event_dict = event.model_dump()
        restored = MemoryEvent.model_validate(event_dict)

        assert restored.event_type == event.event_type
        assert restored.content == event.content
        assert restored.metadata == event.metadata

    @settings(max_examples=100, deadline=None)
    @given(
        st.text(min_size=1, max_size=50, alphabet=st.characters(
            whitelist_categories=("Lu", "Ll", "Nd"),
            whitelist_characters="_-"
        )),
        st.lists(st.emails(), max_size=5),
        st.lists(st.text(min_size=1, max_size=20), max_size=5),
    )
    def test_user_preference_memory_round_trip(
        self, user_id: str, important_senders: list[str], priority_keywords: list[str]
    ) -> None:
        """For any valid user preferences, serialization round-trip preserves data."""
        prefs = UserPreferenceMemory(
            user_id=user_id,
            important_senders=important_senders,
            priority_keywords=priority_keywords,
        )

        # Serialize to dict and back
        prefs_dict = prefs.model_dump()
        restored = UserPreferenceMemory.model_validate(prefs_dict)

        assert restored.user_id == prefs.user_id
        assert restored.important_senders == prefs.important_senders
        assert restored.priority_keywords == prefs.priority_keywords

    @settings(max_examples=50, deadline=None)
    @given(
        st.text(min_size=1, max_size=50, alphabet=st.characters(
            whitelist_categories=("Lu", "Ll", "Nd"),
            whitelist_characters="_-"
        )),
    )
    def test_memory_service_initialization(self, user_id: str) -> None:
        """Memory service can be initialized with any valid user_id."""
        service = EmailAgentMemoryService(memory_id="", region="us-west-2")

        # Service should be created without errors
        assert service is not None
        assert service.region == "us-west-2"

    @settings(max_examples=50, deadline=None)
    @given(
        st.text(min_size=1, max_size=50, alphabet=st.characters(
            whitelist_categories=("Lu", "Ll", "Nd"),
            whitelist_characters="_-"
        )),
    )
    def test_memory_hook_initialization(self, user_id: str) -> None:
        """Memory hook can be initialized with any valid user_id."""
        service = EmailAgentMemoryService(memory_id="", region="us-west-2")
        hook = EmailAgentMemoryHook(memory_service=service, user_id=user_id)

        # Hook should be created without errors
        assert hook is not None
        assert hook.user_id == user_id

    @settings(max_examples=50, deadline=None)
    @given(
        st.lists(
            st.tuples(
                st.sampled_from(["user", "assistant"]),
                st.text(min_size=1, max_size=200),
            ),
            min_size=1,
            max_size=10,
        ),
    )
    def test_conversation_context_formatting(
        self, turns: list[tuple[str, str]]
    ) -> None:
        """Conversation context is properly formatted from turns."""
        service = EmailAgentMemoryService(memory_id="", region="us-west-2")
        hook = EmailAgentMemoryHook(memory_service=service, user_id="test_user")

        # Add turns to hook's conversation history
        for role, content in turns:
            hook._conversation_history.append(ConversationTurn(role=role, content=content))

        # Get context
        context = hook.get_conversation_context(k=len(turns))

        # Verify context contains all turns
        for role, content in turns:
            role_label = "User" if role == "user" else "Assistant"
            assert content in context

    @settings(max_examples=100, deadline=None)
    @given(
        st.text(min_size=1, max_size=50, alphabet=st.characters(
            whitelist_categories=("Lu", "Ll", "Nd"),
            whitelist_characters="_-"
        )),
        st.dictionaries(
            st.emails(),
            st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False),
            max_size=5,
        ),
    )
    def test_user_preference_sender_weights_preserved(
        self, user_id: str, sender_weights: dict[str, float]
    ) -> None:
        """Sender weights are preserved through serialization."""
        prefs = UserPreferenceMemory(
            user_id=user_id,
            sender_weights=sender_weights,
        )

        # Serialize to JSON and back
        json_str = prefs.model_dump_json()
        restored = UserPreferenceMemory.model_validate_json(json_str)

        assert restored.sender_weights == prefs.sender_weights



# Property 8: Preference-Aware Recommendations Tests
# Validates: Requirements 3.6

from app.agent.email_agent import _apply_user_preferences


class TestPreferenceAwareRecommendations:
    """Property tests for preference-aware recommendations.

    Property 8: Preference-Aware Recommendations
    Validates: Requirements 3.6

    For any valid email and user preferences:
    - Sender preferences are correctly applied
    - Priority keywords boost priority appropriately
    - Important senders list affects recommendations
    - Category preferences are respected
    - Sender weights influence priority
    """

    @settings(max_examples=50, deadline=None)
    @given(email_data_strategy())
    def test_auto_archive_preference_applied(self, email_data: dict[str, Any]) -> None:
        """Emails from auto-archive senders should be archived."""
        user_preferences = {
            "sender_preferences": {
                email_data["sender"]: {"auto_archive": True}
            }
        }

        result = generate_recommendation(
            email_id=email_data["email_id"],
            sender=email_data["sender"],
            subject=email_data["subject"],
            body=email_data["body"],
            priority_level=PriorityLevel.HIGH.value,
            requires_response=True,
            user_preferences=user_preferences,
        )

        # Auto-archive should override other actions
        assert "archive" in result["suggested_actions"]
        assert result["preference_applied"] is True

    @settings(max_examples=50, deadline=None)
    @given(email_data_strategy())
    def test_priority_boost_preference_applied(self, email_data: dict[str, Any]) -> None:
        """Emails from priority-boosted senders should have boosted priority."""
        user_preferences = {
            "sender_preferences": {
                email_data["sender"]: {"priority_boost": True}
            }
        }

        result = _apply_user_preferences(
            sender=email_data["sender"],
            subject=email_data["subject"],
            body=email_data["body"],
            priority_level=PriorityLevel.LOW.value,
            user_preferences=user_preferences,
        )

        # Priority should be boosted
        assert result is not None
        assert result["adjusted_priority"] in [
            PriorityLevel.MEDIUM.value,
            PriorityLevel.HIGH.value,
        ]

    @settings(max_examples=50, deadline=None)
    @given(email_data_strategy())
    def test_important_senders_boost_priority(self, email_data: dict[str, Any]) -> None:
        """Emails from important senders should have boosted priority."""
        user_preferences = {
            "important_senders": [email_data["sender"]]
        }

        result = _apply_user_preferences(
            sender=email_data["sender"],
            subject=email_data["subject"],
            body=email_data["body"],
            priority_level=PriorityLevel.LOW.value,
            user_preferences=user_preferences,
        )

        # Priority should be boosted for important senders
        assert result is not None
        assert result["adjusted_priority"] == PriorityLevel.MEDIUM.value

    @settings(max_examples=50, deadline=None)
    @given(
        email_data_strategy(),
        st.lists(st.text(min_size=3, max_size=15), min_size=1, max_size=5),
    )
    def test_priority_keywords_boost_priority(
        self, email_data: dict[str, Any], keywords: list[str]
    ) -> None:
        """Emails containing priority keywords should have boosted priority."""
        # Add a keyword to the subject
        keyword = keywords[0]
        email_data["subject"] = f"{email_data['subject']} {keyword}"

        user_preferences = {
            "priority_keywords": keywords
        }

        result = _apply_user_preferences(
            sender=email_data["sender"],
            subject=email_data["subject"],
            body=email_data["body"],
            priority_level=PriorityLevel.LOW.value,
            user_preferences=user_preferences,
        )

        # Priority should be boosted when keywords match
        assert result is not None
        assert result["adjusted_priority"] in [
            PriorityLevel.MEDIUM.value,
            PriorityLevel.HIGH.value,
        ]

    @settings(max_examples=50, deadline=None)
    @given(email_data_strategy())
    def test_high_sender_weight_boosts_priority(self, email_data: dict[str, Any]) -> None:
        """Emails from high-weight senders should have high priority."""
        user_preferences = {
            "sender_weights": {
                email_data["sender"]: 0.9  # High weight
            }
        }

        result = _apply_user_preferences(
            sender=email_data["sender"],
            subject=email_data["subject"],
            body=email_data["body"],
            priority_level=PriorityLevel.LOW.value,
            user_preferences=user_preferences,
        )

        # High weight should boost to high priority
        assert result is not None
        assert result["adjusted_priority"] == PriorityLevel.HIGH.value

    @settings(max_examples=50, deadline=None)
    @given(email_data_strategy())
    def test_low_sender_weight_lowers_priority(self, email_data: dict[str, Any]) -> None:
        """Emails from low-weight senders should have low priority."""
        user_preferences = {
            "sender_weights": {
                email_data["sender"]: 0.1  # Low weight
            }
        }

        result = _apply_user_preferences(
            sender=email_data["sender"],
            subject=email_data["subject"],
            body=email_data["body"],
            priority_level=PriorityLevel.HIGH.value,
            user_preferences=user_preferences,
        )

        # Low weight should lower priority
        assert result is not None
        assert result["adjusted_priority"] == PriorityLevel.LOW.value

    @settings(max_examples=50, deadline=None)
    @given(email_data_strategy())
    def test_no_preferences_returns_none(self, email_data: dict[str, Any]) -> None:
        """When no preferences match, _apply_user_preferences returns None."""
        user_preferences = {
            "sender_preferences": {},
            "important_senders": [],
            "priority_keywords": [],
            "sender_weights": {},
        }

        result = _apply_user_preferences(
            sender=email_data["sender"],
            subject=email_data["subject"],
            body=email_data["body"],
            priority_level=PriorityLevel.MEDIUM.value,
            user_preferences=user_preferences,
        )

        # No matching preferences should return None
        assert result is None

    @settings(max_examples=50, deadline=None)
    @given(email_data_strategy())
    def test_recommendation_without_preferences(self, email_data: dict[str, Any]) -> None:
        """Recommendations without preferences should use default logic."""
        result = generate_recommendation(
            email_id=email_data["email_id"],
            sender=email_data["sender"],
            subject=email_data["subject"],
            body=email_data["body"],
            priority_level=PriorityLevel.MEDIUM.value,
            requires_response=False,
            user_preferences=None,
        )

        # Should have at least one action and recommendation
        assert len(result["suggested_actions"]) >= 1
        assert len(result["recommendations"]) >= 1
        assert result["preference_applied"] is False

    @settings(max_examples=50, deadline=None)
    @given(
        email_data_strategy(),
        st.sampled_from([PriorityLevel.LOW, PriorityLevel.MEDIUM, PriorityLevel.HIGH]),
    )
    def test_category_auto_archive_preference(
        self, email_data: dict[str, Any], priority: PriorityLevel
    ) -> None:
        """Category auto-archive preference should archive emails."""
        # Make the email promotional
        email_data["body"] = f"{email_data['body']} unsubscribe from this newsletter"

        user_preferences = {
            "category_preferences": {
                "promotional": {"auto_archive": True}
            }
        }

        result = generate_recommendation(
            email_id=email_data["email_id"],
            sender=email_data["sender"],
            subject=email_data["subject"],
            body=email_data["body"],
            priority_level=priority.value,
            requires_response=False,
            user_preferences=user_preferences,
        )

        # Promotional emails should be archived
        assert "archive" in result["suggested_actions"]
        assert result["preference_applied"] is True


# Property 14: Digest Completeness Tests
# Validates: Requirements 6.1, 6.2

from app.agent.email_agent import (
    DailyDigestResult,
    DigestActionItem,
    DigestPriorityBreakdown,
    DigestRecommendation,
    EmailAgentService,
    _priority_to_int,
)


class TestDigestCompleteness:
    """Property tests for digest completeness.

    Property 14: Digest Completeness
    Validates: Requirements 6.1, 6.2

    For any daily digest generated from a set of emails:
    - Total email count matches input count
    - Breakdown by priority level sums to total
    - At least one recommendation if any emails exist
    """

    @settings(max_examples=100, deadline=None)
    @given(
        st.lists(email_data_strategy(), min_size=0, max_size=20),
        st.dates(min_value=datetime(2020, 1, 1).date(), max_value=datetime(2030, 1, 1).date()),
    )
    def test_digest_total_emails_matches_input(
        self, emails: list[dict[str, Any]], date: datetime
    ) -> None:
        """For any set of emails, digest total_emails matches input count."""
        # Convert emails to the expected format
        formatted_emails = [
            {
                "id": email["email_id"],
                "sender": email["sender"],
                "subject": email["subject"],
                "body": email["body"],
                "received_at": email["received_at"],
            }
            for email in emails
        ]

        service = EmailAgentService.__new__(EmailAgentService)
        service.model_id = "test"
        service.region = "us-west-2"

        digest = service.generate_daily_digest(
            emails=formatted_emails,
            date=date.isoformat(),
            user_preferences=None,
        )

        # Total emails should match input count
        assert digest.total_emails == len(emails)

    @settings(max_examples=100, deadline=None)
    @given(
        st.lists(email_data_strategy(), min_size=0, max_size=20),
        st.dates(min_value=datetime(2020, 1, 1).date(), max_value=datetime(2030, 1, 1).date()),
    )
    def test_digest_priority_breakdown_sums_to_total(
        self, emails: list[dict[str, Any]], date: datetime
    ) -> None:
        """For any set of emails, priority breakdown sums to total_emails."""
        formatted_emails = [
            {
                "id": email["email_id"],
                "sender": email["sender"],
                "subject": email["subject"],
                "body": email["body"],
                "received_at": email["received_at"],
            }
            for email in emails
        ]

        service = EmailAgentService.__new__(EmailAgentService)
        service.model_id = "test"
        service.region = "us-west-2"

        digest = service.generate_daily_digest(
            emails=formatted_emails,
            date=date.isoformat(),
            user_preferences=None,
        )

        # Priority breakdown should sum to total
        priority_sum = (
            digest.by_priority.critical
            + digest.by_priority.high
            + digest.by_priority.medium
            + digest.by_priority.low
        )
        assert priority_sum == digest.total_emails

    @settings(max_examples=100, deadline=None)
    @given(
        st.lists(email_data_strategy(), min_size=1, max_size=20),
        st.dates(min_value=datetime(2020, 1, 1).date(), max_value=datetime(2030, 1, 1).date()),
    )
    def test_digest_has_recommendations_when_emails_exist(
        self, emails: list[dict[str, Any]], date: datetime
    ) -> None:
        """For any non-empty set of emails, digest has at least one recommendation."""
        formatted_emails = [
            {
                "id": email["email_id"],
                "sender": email["sender"],
                "subject": email["subject"],
                "body": email["body"],
                "received_at": email["received_at"],
            }
            for email in emails
        ]

        service = EmailAgentService.__new__(EmailAgentService)
        service.model_id = "test"
        service.region = "us-west-2"

        digest = service.generate_daily_digest(
            emails=formatted_emails,
            date=date.isoformat(),
            user_preferences=None,
        )

        # Should have at least one recommendation when emails exist
        assert len(digest.key_recommendations) >= 1

    @settings(max_examples=50, deadline=None)
    @given(
        st.dates(min_value=datetime(2020, 1, 1).date(), max_value=datetime(2030, 1, 1).date()),
    )
    def test_empty_digest_has_zero_counts(self, date: datetime) -> None:
        """For empty email list, digest has zero counts and empty lists."""
        service = EmailAgentService.__new__(EmailAgentService)
        service.model_id = "test"
        service.region = "us-west-2"

        digest = service.generate_daily_digest(
            emails=[],
            date=date.isoformat(),
            user_preferences=None,
        )

        assert digest.total_emails == 0
        assert digest.by_priority.critical == 0
        assert digest.by_priority.high == 0
        assert digest.by_priority.medium == 0
        assert digest.by_priority.low == 0
        assert len(digest.top_action_items) == 0
        assert len(digest.key_recommendations) == 0

    @settings(max_examples=100, deadline=None)
    @given(
        st.lists(email_data_strategy(), min_size=0, max_size=20),
        st.dates(min_value=datetime(2020, 1, 1).date(), max_value=datetime(2030, 1, 1).date()),
    )
    def test_digest_date_matches_input(
        self, emails: list[dict[str, Any]], date: datetime
    ) -> None:
        """For any digest, the date field matches the input date."""
        formatted_emails = [
            {
                "id": email["email_id"],
                "sender": email["sender"],
                "subject": email["subject"],
                "body": email["body"],
                "received_at": email["received_at"],
            }
            for email in emails
        ]

        service = EmailAgentService.__new__(EmailAgentService)
        service.model_id = "test"
        service.region = "us-west-2"

        date_str = date.isoformat()
        digest = service.generate_daily_digest(
            emails=formatted_emails,
            date=date_str,
            user_preferences=None,
        )

        assert digest.date == date_str

    @settings(max_examples=100, deadline=None)
    @given(
        st.lists(email_data_strategy(), min_size=0, max_size=20),
        st.dates(min_value=datetime(2020, 1, 1).date(), max_value=datetime(2030, 1, 1).date()),
    )
    def test_digest_summary_is_non_empty(
        self, emails: list[dict[str, Any]], date: datetime
    ) -> None:
        """For any digest, the summary field is non-empty."""
        formatted_emails = [
            {
                "id": email["email_id"],
                "sender": email["sender"],
                "subject": email["subject"],
                "body": email["body"],
                "received_at": email["received_at"],
            }
            for email in emails
        ]

        service = EmailAgentService.__new__(EmailAgentService)
        service.model_id = "test"
        service.region = "us-west-2"

        digest = service.generate_daily_digest(
            emails=formatted_emails,
            date=date.isoformat(),
            user_preferences=None,
        )

        # Summary should always be non-empty
        assert len(digest.summary) > 0

    @settings(max_examples=50, deadline=None)
    @given(
        st.lists(email_data_strategy(), min_size=6, max_size=20),
        st.dates(min_value=datetime(2020, 1, 1).date(), max_value=datetime(2030, 1, 1).date()),
    )
    def test_digest_limits_top_items(
        self, emails: list[dict[str, Any]], date: datetime
    ) -> None:
        """For any digest, top items are limited to 5."""
        formatted_emails = [
            {
                "id": email["email_id"],
                "sender": email["sender"],
                "subject": email["subject"],
                "body": email["body"],
                "received_at": email["received_at"],
            }
            for email in emails
        ]

        service = EmailAgentService.__new__(EmailAgentService)
        service.model_id = "test"
        service.region = "us-west-2"

        digest = service.generate_daily_digest(
            emails=formatted_emails,
            date=date.isoformat(),
            user_preferences=None,
        )

        # Top items should be limited to 5
        assert len(digest.top_action_items) <= 5
        assert len(digest.key_recommendations) <= 5

    @settings(max_examples=100, deadline=None)
    @given(
        st.lists(email_data_strategy(), min_size=1, max_size=20),
        st.dates(min_value=datetime(2020, 1, 1).date(), max_value=datetime(2030, 1, 1).date()),
    )
    def test_digest_recommendations_have_valid_action_types(
        self, emails: list[dict[str, Any]], date: datetime
    ) -> None:
        """For any digest, all recommendations have valid action types."""
        formatted_emails = [
            {
                "id": email["email_id"],
                "sender": email["sender"],
                "subject": email["subject"],
                "body": email["body"],
                "received_at": email["received_at"],
            }
            for email in emails
        ]

        service = EmailAgentService.__new__(EmailAgentService)
        service.model_id = "test"
        service.region = "us-west-2"

        digest = service.generate_daily_digest(
            emails=formatted_emails,
            date=date.isoformat(),
            user_preferences=None,
        )

        valid_actions = [a for a in ActionType]
        for rec in digest.key_recommendations:
            assert rec.action_type in valid_actions

    @settings(max_examples=100, deadline=None)
    @given(
        st.lists(email_data_strategy(), min_size=1, max_size=20),
        st.dates(min_value=datetime(2020, 1, 1).date(), max_value=datetime(2030, 1, 1).date()),
    )
    def test_digest_priority_counts_are_non_negative(
        self, emails: list[dict[str, Any]], date: datetime
    ) -> None:
        """For any digest, all priority counts are non-negative."""
        formatted_emails = [
            {
                "id": email["email_id"],
                "sender": email["sender"],
                "subject": email["subject"],
                "body": email["body"],
                "received_at": email["received_at"],
            }
            for email in emails
        ]

        service = EmailAgentService.__new__(EmailAgentService)
        service.model_id = "test"
        service.region = "us-west-2"

        digest = service.generate_daily_digest(
            emails=formatted_emails,
            date=date.isoformat(),
            user_preferences=None,
        )

        assert digest.by_priority.critical >= 0
        assert digest.by_priority.high >= 0
        assert digest.by_priority.medium >= 0
        assert digest.by_priority.low >= 0


class TestDigestHelperFunctions:
    """Property tests for digest helper functions."""

    @settings(max_examples=100, deadline=None)
    @given(st.sampled_from([PriorityLevel.CRITICAL, PriorityLevel.HIGH, PriorityLevel.MEDIUM, PriorityLevel.LOW]))
    def test_priority_to_int_returns_valid_score(self, priority: PriorityLevel) -> None:
        """For any priority level, _priority_to_int returns a valid score (1-10)."""
        score = _priority_to_int(priority)
        assert 1 <= score <= 10

    def test_priority_to_int_ordering(self) -> None:
        """Priority scores should be ordered: CRITICAL > HIGH > MEDIUM > LOW."""
        critical_score = _priority_to_int(PriorityLevel.CRITICAL)
        high_score = _priority_to_int(PriorityLevel.HIGH)
        medium_score = _priority_to_int(PriorityLevel.MEDIUM)
        low_score = _priority_to_int(PriorityLevel.LOW)

        assert critical_score > high_score
        assert high_score > medium_score
        assert medium_score > low_score


class TestDigestModelRoundTrip:
    """Property tests for digest model serialization round-trip."""

    @settings(max_examples=100, deadline=None)
    @given(
        st.text(min_size=1, max_size=50, alphabet=st.characters(
            whitelist_categories=("Lu", "Ll", "Nd"),
            whitelist_characters="_-"
        )),
        st.text(min_size=1, max_size=200),
        st.integers(min_value=1, max_value=10),
    )
    def test_digest_action_item_round_trip(
        self, email_id: str, task: str, priority: int
    ) -> None:
        """For any valid action item, serialization round-trip preserves data."""
        item = DigestActionItem(
            email_id=email_id,
            task=task,
            deadline=None,
            priority=priority,
            source_subject="Test Subject",
        )

        # Serialize to dict and back
        item_dict = item.model_dump()
        restored = DigestActionItem.model_validate(item_dict)

        assert restored.email_id == item.email_id
        assert restored.task == item.task
        assert restored.priority == item.priority

    @settings(max_examples=100, deadline=None)
    @given(
        st.text(min_size=1, max_size=50, alphabet=st.characters(
            whitelist_categories=("Lu", "Ll", "Nd"),
            whitelist_characters="_-"
        )),
        st.sampled_from([a for a in ActionType]),
        st.text(min_size=1, max_size=200),
        st.integers(min_value=1, max_value=10),
    )
    def test_digest_recommendation_round_trip(
        self, email_id: str, action_type: ActionType, suggestion: str, priority: int
    ) -> None:
        """For any valid recommendation, serialization round-trip preserves data."""
        rec = DigestRecommendation(
            email_id=email_id,
            action_type=action_type,
            suggestion=suggestion,
            priority=priority,
            source_subject="Test Subject",
        )

        # Serialize to dict and back
        rec_dict = rec.model_dump()
        restored = DigestRecommendation.model_validate(rec_dict)

        assert restored.email_id == rec.email_id
        assert restored.action_type == rec.action_type
        assert restored.suggestion == rec.suggestion
        assert restored.priority == rec.priority

    @settings(max_examples=100, deadline=None)
    @given(
        st.integers(min_value=0, max_value=100),
        st.integers(min_value=0, max_value=100),
        st.integers(min_value=0, max_value=100),
        st.integers(min_value=0, max_value=100),
    )
    def test_digest_priority_breakdown_round_trip(
        self, critical: int, high: int, medium: int, low: int
    ) -> None:
        """For any valid priority breakdown, serialization round-trip preserves data."""
        breakdown = DigestPriorityBreakdown(
            critical=critical,
            high=high,
            medium=medium,
            low=low,
        )

        # Serialize to dict and back
        breakdown_dict = breakdown.model_dump()
        restored = DigestPriorityBreakdown.model_validate(breakdown_dict)

        assert restored.critical == breakdown.critical
        assert restored.high == breakdown.high
        assert restored.medium == breakdown.medium
        assert restored.low == breakdown.low

    @settings(max_examples=100, deadline=None)
    @given(
        st.integers(min_value=0, max_value=100),
        st.integers(min_value=0, max_value=100),
        st.integers(min_value=0, max_value=100),
        st.integers(min_value=0, max_value=100),
    )
    def test_digest_priority_breakdown_total_property(
        self, critical: int, high: int, medium: int, low: int
    ) -> None:
        """For any priority breakdown, total property equals sum of counts."""
        breakdown = DigestPriorityBreakdown(
            critical=critical,
            high=high,
            medium=medium,
            low=low,
        )

        expected_total = critical + high + medium + low
        assert breakdown.total == expected_total

    @settings(max_examples=50, deadline=None)
    @given(
        st.dates(min_value=datetime(2020, 1, 1).date(), max_value=datetime(2030, 1, 1).date()),
        st.integers(min_value=0, max_value=100),
        st.text(min_size=1, max_size=500),
    )
    def test_daily_digest_result_round_trip(
        self, date: datetime, total_emails: int, summary: str
    ) -> None:
        """For any valid digest result, serialization round-trip preserves data."""
        digest = DailyDigestResult(
            date=date.isoformat(),
            total_emails=total_emails,
            by_priority=DigestPriorityBreakdown(
                critical=total_emails // 4,
                high=total_emails // 4,
                medium=total_emails // 4,
                low=total_emails - 3 * (total_emails // 4),
            ),
            top_action_items=[],
            key_recommendations=[],
            summary=summary,
        )

        # Serialize to JSON and back
        json_str = digest.model_dump_json()
        restored = DailyDigestResult.model_validate_json(json_str)

        assert restored.date == digest.date
        assert restored.total_emails == digest.total_emails
        assert restored.summary == digest.summary
