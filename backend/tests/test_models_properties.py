"""Property-based tests for data models serialization.

Feature: personalized-email-agent, Property 18: API Serialization Round-Trip
Validates: Requirements 7.5, 7.6
"""

import json
from datetime import datetime

from hypothesis import given, settings, strategies as st

from app.models import (
    ActionItem,
    ActionItemStatus,
    ActionType,
    AuthTokens,
    DailyDigest,
    Email,
    EmailAnalysis,
    EmailCategory,
    EmailMetadata,
    EmailSummary,
    PriorityBreakdown,
    PriorityLevel,
    Recommendation,
    Sentiment,
    UrgencyLevel,
    UserPreferences,
    UserSession,
)


# Custom strategies for generating valid model instances
@st.composite
def email_metadata_strategy(draw: st.DrawFn) -> EmailMetadata:
    """Generate valid EmailMetadata instances."""
    return EmailMetadata(
        message_id=draw(st.text(min_size=1, max_size=50, alphabet=st.characters(
            whitelist_categories=("Lu", "Ll", "Nd"),
            whitelist_characters="_-"
        ))),
        thread_id=draw(st.text(min_size=1, max_size=50, alphabet=st.characters(
            whitelist_categories=("Lu", "Ll", "Nd"),
            whitelist_characters="_-"
        ))),
        sender=draw(st.emails()),
        sender_name=draw(st.text(max_size=100)),
        recipients=draw(st.lists(st.emails(), max_size=5)),
        subject=draw(st.text(min_size=1, max_size=200)),
        date=draw(st.datetimes(min_value=datetime(2020, 1, 1), max_value=datetime(2030, 1, 1))),
        labels=draw(st.lists(
            st.sampled_from(["INBOX", "IMPORTANT", "STARRED", "UNREAD", "SENT"]),
            max_size=5
        )),
        snippet=draw(st.text(max_size=200)),
        has_attachments=draw(st.booleans()),
    )


@st.composite
def email_strategy(draw: st.DrawFn) -> Email:
    """Generate valid Email instances."""
    return Email(
        metadata=draw(email_metadata_strategy()),
        body_plain=draw(st.text(min_size=1, max_size=1000)),
        body_html=draw(st.one_of(st.none(), st.text(max_size=1000))),
        attachments=draw(st.lists(
            st.fixed_dictionaries({
                "filename": st.text(min_size=1, max_size=50),
                "mime_type": st.sampled_from(["application/pdf", "image/png", "text/plain"]),
            }),
            max_size=3
        )),
    )


@st.composite
def email_summary_strategy(draw: st.DrawFn) -> EmailSummary:
    """Generate valid EmailSummary instances."""
    return EmailSummary(
        email_id=draw(st.text(min_size=1, max_size=50, alphabet=st.characters(
            whitelist_categories=("Lu", "Ll", "Nd"),
            whitelist_characters="_-"
        ))),
        key_points=draw(st.lists(st.text(min_size=1, max_size=100), min_size=1, max_size=5)),
        sender_context=draw(st.text(max_size=200)),
        urgency_level=draw(st.sampled_from(list(UrgencyLevel))),
        sentiment=draw(st.sampled_from(list(Sentiment))),
        category=draw(st.sampled_from(list(EmailCategory))),
    )


@st.composite
def recommendation_strategy(draw: st.DrawFn) -> Recommendation:
    """Generate valid Recommendation instances."""
    return Recommendation(
        email_id=draw(st.text(min_size=1, max_size=50, alphabet=st.characters(
            whitelist_categories=("Lu", "Ll", "Nd"),
            whitelist_characters="_-"
        ))),
        action_type=draw(st.sampled_from(list(ActionType))),
        suggestion=draw(st.text(min_size=1, max_size=500)),
        priority=draw(st.integers(min_value=1, max_value=10)),
        deadline=draw(st.one_of(st.none(), st.text(min_size=1, max_size=20))),
    )


@st.composite
def action_item_strategy(draw: st.DrawFn) -> ActionItem:
    """Generate valid ActionItem instances."""
    return ActionItem(
        email_id=draw(st.text(min_size=1, max_size=50, alphabet=st.characters(
            whitelist_categories=("Lu", "Ll", "Nd"),
            whitelist_characters="_-"
        ))),
        task=draw(st.text(min_size=1, max_size=200)),
        deadline=draw(st.one_of(st.none(), st.text(min_size=1, max_size=20))),
        assignee=draw(st.one_of(st.none(), st.text(min_size=1, max_size=50))),
        status=draw(st.sampled_from(list(ActionItemStatus))),
    )


@st.composite
def email_analysis_strategy(draw: st.DrawFn) -> EmailAnalysis:
    """Generate valid EmailAnalysis instances."""
    return EmailAnalysis(
        summary=draw(email_summary_strategy()),
        recommendations=draw(st.lists(recommendation_strategy(), max_size=3)),
        action_items=draw(st.lists(action_item_strategy(), max_size=3)),
        priority=draw(st.sampled_from(list(PriorityLevel))),
    )


@st.composite
def auth_tokens_strategy(draw: st.DrawFn) -> AuthTokens:
    """Generate valid AuthTokens instances."""
    return AuthTokens(
        access_token=draw(st.text(min_size=10, max_size=500, alphabet=st.characters(
            whitelist_categories=("Lu", "Ll", "Nd"),
            whitelist_characters="_-."
        ))),
        refresh_token=draw(st.text(min_size=10, max_size=500, alphabet=st.characters(
            whitelist_categories=("Lu", "Ll", "Nd"),
            whitelist_characters="_-."
        ))),
        id_token=draw(st.text(min_size=10, max_size=500, alphabet=st.characters(
            whitelist_categories=("Lu", "Ll", "Nd"),
            whitelist_characters="_-."
        ))),
        expires_in=draw(st.integers(min_value=60, max_value=86400)),
        gmail_token=draw(st.text(min_size=10, max_size=500, alphabet=st.characters(
            whitelist_categories=("Lu", "Ll", "Nd"),
            whitelist_characters="_-."
        ))),
        token_type=draw(st.just("Bearer")),
    )


@st.composite
def user_session_strategy(draw: st.DrawFn) -> UserSession:
    """Generate valid UserSession instances."""
    created = draw(st.datetimes(min_value=datetime(2020, 1, 1), max_value=datetime(2025, 1, 1)))
    expires = draw(st.datetimes(min_value=datetime(2025, 1, 2), max_value=datetime(2030, 1, 1)))
    return UserSession(
        user_id=draw(st.text(min_size=1, max_size=50, alphabet=st.characters(
            whitelist_categories=("Lu", "Ll", "Nd"),
            whitelist_characters="_-"
        ))),
        email=draw(st.emails()),
        tokens=draw(auth_tokens_strategy()),
        created_at=created,
        expires_at=expires,
        display_name=draw(st.one_of(st.none(), st.text(min_size=1, max_size=100))),
    )


@st.composite
def priority_breakdown_strategy(draw: st.DrawFn) -> PriorityBreakdown:
    """Generate valid PriorityBreakdown instances."""
    return PriorityBreakdown(
        critical=draw(st.integers(min_value=0, max_value=100)),
        high=draw(st.integers(min_value=0, max_value=100)),
        medium=draw(st.integers(min_value=0, max_value=100)),
        low=draw(st.integers(min_value=0, max_value=100)),
    )


@st.composite
def daily_digest_strategy(draw: st.DrawFn) -> DailyDigest:
    """Generate valid DailyDigest instances."""
    breakdown = draw(priority_breakdown_strategy())
    return DailyDigest(
        date=draw(st.dates(min_value=datetime(2020, 1, 1).date())).isoformat(),
        total_emails=breakdown.total,
        by_priority=breakdown,
        top_action_items=draw(st.lists(action_item_strategy(), max_size=5)),
        key_recommendations=draw(st.lists(recommendation_strategy(), max_size=5)),
        summary=draw(st.text(max_size=500)),
        created_at=draw(st.datetimes(min_value=datetime(2020, 1, 1), max_value=datetime(2030, 1, 1))),
    )


@st.composite
def user_preferences_strategy(draw: st.DrawFn) -> UserPreferences:
    """Generate valid UserPreferences instances."""
    return UserPreferences(
        user_id=draw(st.text(min_size=1, max_size=50, alphabet=st.characters(
            whitelist_categories=("Lu", "Ll", "Nd"),
            whitelist_characters="_-"
        ))),
        important_senders=draw(st.lists(st.emails(), max_size=10)),
        priority_keywords=draw(st.lists(st.text(min_size=1, max_size=20), max_size=10)),
        sender_weights=draw(st.dictionaries(
            st.emails(),
            st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False),
            max_size=5
        )),
        response_preferences=draw(st.dictionaries(
            st.text(min_size=1, max_size=20),
            st.text(min_size=1, max_size=50),
            max_size=5
        )),
        default_priority=draw(st.sampled_from(list(PriorityLevel))),
        created_at=draw(st.one_of(
            st.none(),
            st.datetimes(min_value=datetime(2020, 1, 1), max_value=datetime(2030, 1, 1))
        )),
        updated_at=draw(st.one_of(
            st.none(),
            st.datetimes(min_value=datetime(2020, 1, 1), max_value=datetime(2030, 1, 1))
        )),
    )


# Property Tests for API Serialization Round-Trip
# Feature: personalized-email-agent, Property 18: API Serialization Round-Trip
# Validates: Requirements 7.5, 7.6


class TestAPISerializationRoundTrip:
    """Property tests for JSON serialization round-trip of all models."""

    @settings(max_examples=100, deadline=None)
    @given(email_summary_strategy())
    def test_email_summary_round_trip(self, summary: EmailSummary) -> None:
        """For any valid EmailSummary, serialize to JSON and deserialize back produces equivalent object."""
        json_str = summary.model_dump_json()
        restored = EmailSummary.model_validate_json(json_str)
        assert restored == summary

    @settings(max_examples=100, deadline=None)
    @given(recommendation_strategy())
    def test_recommendation_round_trip(self, recommendation: Recommendation) -> None:
        """For any valid Recommendation, serialize to JSON and deserialize back produces equivalent object."""
        json_str = recommendation.model_dump_json()
        restored = Recommendation.model_validate_json(json_str)
        assert restored == recommendation

    @settings(max_examples=100, deadline=None)
    @given(action_item_strategy())
    def test_action_item_round_trip(self, action_item: ActionItem) -> None:
        """For any valid ActionItem, serialize to JSON and deserialize back produces equivalent object."""
        json_str = action_item.model_dump_json()
        restored = ActionItem.model_validate_json(json_str)
        assert restored == action_item

    @settings(max_examples=100, deadline=None)
    @given(email_metadata_strategy())
    def test_email_metadata_round_trip(self, metadata: EmailMetadata) -> None:
        """For any valid EmailMetadata, serialize to JSON and deserialize back produces equivalent object."""
        json_str = metadata.model_dump_json()
        restored = EmailMetadata.model_validate_json(json_str)
        assert restored == metadata

    @settings(max_examples=100, deadline=None)
    @given(email_strategy())
    def test_email_round_trip(self, email: Email) -> None:
        """For any valid Email, serialize to JSON and deserialize back produces equivalent object."""
        json_str = email.model_dump_json()
        restored = Email.model_validate_json(json_str)
        assert restored == email

    @settings(max_examples=100, deadline=None)
    @given(email_analysis_strategy())
    def test_email_analysis_round_trip(self, analysis: EmailAnalysis) -> None:
        """For any valid EmailAnalysis, serialize to JSON and deserialize back produces equivalent object."""
        json_str = analysis.model_dump_json()
        restored = EmailAnalysis.model_validate_json(json_str)
        assert restored == analysis

    @settings(max_examples=100, deadline=None)
    @given(auth_tokens_strategy())
    def test_auth_tokens_round_trip(self, tokens: AuthTokens) -> None:
        """For any valid AuthTokens, serialize to JSON and deserialize back produces equivalent object."""
        json_str = tokens.model_dump_json()
        restored = AuthTokens.model_validate_json(json_str)
        assert restored == tokens

    @settings(max_examples=100, deadline=None)
    @given(user_session_strategy())
    def test_user_session_round_trip(self, session: UserSession) -> None:
        """For any valid UserSession, serialize to JSON and deserialize back produces equivalent object."""
        json_str = session.model_dump_json()
        restored = UserSession.model_validate_json(json_str)
        assert restored == session

    @settings(max_examples=100, deadline=None)
    @given(daily_digest_strategy())
    def test_daily_digest_round_trip(self, digest: DailyDigest) -> None:
        """For any valid DailyDigest, serialize to JSON and deserialize back produces equivalent object."""
        json_str = digest.model_dump_json()
        restored = DailyDigest.model_validate_json(json_str)
        assert restored == digest

    @settings(max_examples=100, deadline=None)
    @given(user_preferences_strategy())
    def test_user_preferences_round_trip(self, preferences: UserPreferences) -> None:
        """For any valid UserPreferences, serialize to JSON and deserialize back produces equivalent object."""
        json_str = preferences.model_dump_json()
        restored = UserPreferences.model_validate_json(json_str)
        assert restored == preferences

    @settings(max_examples=100, deadline=None)
    @given(email_summary_strategy())
    def test_email_summary_dict_round_trip(self, summary: EmailSummary) -> None:
        """For any valid EmailSummary, converting to dict and back produces equivalent object."""
        data = summary.model_dump()
        restored = EmailSummary.model_validate(data)
        assert restored == summary

    @settings(max_examples=100, deadline=None)
    @given(email_analysis_strategy())
    def test_email_analysis_json_string_round_trip(self, analysis: EmailAnalysis) -> None:
        """For any valid EmailAnalysis, JSON string round-trip via json module produces equivalent object."""
        json_str = json.dumps(analysis.model_dump(), default=str)
        data = json.loads(json_str)
        restored = EmailAnalysis.model_validate(data)
        assert restored == analysis
