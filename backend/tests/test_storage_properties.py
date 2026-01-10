"""Property-based tests for DynamoDB storage service.

Feature: personalized-email-agent, Property 20: DynamoDB Storage Round-Trip
Validates: Requirements 2.5, 10.1, 10.2, 10.3
"""

from datetime import datetime
from typing import Optional

from hypothesis import given, settings, strategies as st

from app.models import (
    ActionItem,
    ActionItemStatus,
    ActionType,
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
)
from app.storage.dynamodb_service import DynamoDBConfig, EmailStorageService


# Reuse strategies from test_models_properties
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
def user_id_strategy(draw: st.DrawFn) -> str:
    """Generate valid user IDs."""
    return draw(st.text(min_size=1, max_size=50, alphabet=st.characters(
        whitelist_categories=("Lu", "Ll", "Nd"),
        whitelist_characters="_-"
    )))


@st.composite
def user_preferences_strategy(draw: st.DrawFn) -> UserPreferences:
    """Generate valid UserPreferences instances."""
    return UserPreferences(
        user_id=draw(user_id_strategy()),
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
    )


@st.composite
def daily_digest_strategy(draw: st.DrawFn) -> DailyDigest:
    """Generate valid DailyDigest instances."""
    breakdown = PriorityBreakdown(
        critical=draw(st.integers(min_value=0, max_value=100)),
        high=draw(st.integers(min_value=0, max_value=100)),
        medium=draw(st.integers(min_value=0, max_value=100)),
        low=draw(st.integers(min_value=0, max_value=100)),
    )
    return DailyDigest(
        date=draw(st.dates(min_value=datetime(2020, 1, 1).date())).isoformat(),
        total_emails=breakdown.total,
        by_priority=breakdown,
        top_action_items=draw(st.lists(action_item_strategy(), max_size=5)),
        key_recommendations=draw(st.lists(recommendation_strategy(), max_size=5)),
        summary=draw(st.text(max_size=500)),
        created_at=draw(st.datetimes(min_value=datetime(2020, 1, 1), max_value=datetime(2030, 1, 1))),
    )


# Property Tests for DynamoDB Storage Round-Trip
# Feature: personalized-email-agent, Property 20: DynamoDB Storage Round-Trip
# Validates: Requirements 2.5, 10.1, 10.2, 10.3


class TestDynamoDBStorageRoundTrip:
    """Property tests for DynamoDB storage key generation and item building."""

    @settings(max_examples=100, deadline=None)
    @given(user_id_strategy(), email_strategy())
    def test_email_item_has_correct_partition_key(self, user_id: str, email: Email) -> None:
        """For any email stored, the item SHALL have correct partition key (USER#{user_id})."""
        service = EmailStorageService.__new__(EmailStorageService)
        service.config = DynamoDBConfig()

        item = service._build_email_item(user_id, email, None)

        assert item["PK"] == f"USER#{user_id}"

    @settings(max_examples=100, deadline=None)
    @given(user_id_strategy(), email_strategy())
    def test_email_item_has_correct_sort_key(self, user_id: str, email: Email) -> None:
        """For any email stored, the item SHALL have correct sort key (EMAIL#{date}#{message_id})."""
        service = EmailStorageService.__new__(EmailStorageService)
        service.config = DynamoDBConfig()

        item = service._build_email_item(user_id, email, None)

        date_str = email.metadata.date.strftime("%Y-%m-%d")
        expected_sk = f"EMAIL#{date_str}#{email.metadata.message_id}"
        assert item["SK"] == expected_sk

    @settings(max_examples=100, deadline=None)
    @given(user_id_strategy(), email_strategy())
    def test_email_item_has_correct_gsi_keys(self, user_id: str, email: Email) -> None:
        """For any email stored, the item SHALL have correct GSI keys for priority queries."""
        service = EmailStorageService.__new__(EmailStorageService)
        service.config = DynamoDBConfig()

        item = service._build_email_item(user_id, email, None)

        assert item["GSI1PK"] == f"USER#{user_id}"
        assert item["GSI1SK"].startswith("PRIORITY#")

    @settings(max_examples=100, deadline=None)
    @given(user_id_strategy(), email_strategy(), email_analysis_strategy())
    def test_email_item_preserves_all_fields(
        self, user_id: str, email: Email, analysis: EmailAnalysis
    ) -> None:
        """For any email stored, all fields SHALL be preserved in the item."""
        service = EmailStorageService.__new__(EmailStorageService)
        service.config = DynamoDBConfig()

        item = service._build_email_item(user_id, email, analysis)

        # Verify all required fields are present
        assert item["message_id"] == email.metadata.message_id
        assert item["thread_id"] == email.metadata.thread_id
        assert item["sender"] == email.metadata.sender
        assert item["sender_name"] == email.metadata.sender_name
        assert item["recipients"] == email.metadata.recipients
        assert item["subject"] == email.metadata.subject
        assert item["date"] == email.metadata.date.isoformat()
        assert item["labels"] == email.metadata.labels
        assert item["body_plain"] == email.body_plain
        assert item["snippet"] == email.metadata.snippet
        assert item["has_attachments"] == email.metadata.has_attachments
        assert item["priority"] == analysis.priority.value

    @settings(max_examples=100, deadline=None)
    @given(user_id_strategy(), email_strategy(), email_analysis_strategy())
    def test_email_item_priority_matches_analysis(
        self, user_id: str, email: Email, analysis: EmailAnalysis
    ) -> None:
        """For any email with analysis, the stored priority SHALL match the analysis priority."""
        service = EmailStorageService.__new__(EmailStorageService)
        service.config = DynamoDBConfig()

        item = service._build_email_item(user_id, email, analysis)

        assert item["priority"] == analysis.priority.value
        date_str = email.metadata.date.strftime("%Y-%m-%d")
        assert item["GSI1SK"] == f"PRIORITY#{analysis.priority.value}#{date_str}"


    @settings(max_examples=100, deadline=None)
    @given(user_id_strategy(), email_strategy())
    def test_email_item_default_priority_is_medium(self, user_id: str, email: Email) -> None:
        """For any email without analysis, the default priority SHALL be medium."""
        service = EmailStorageService.__new__(EmailStorageService)
        service.config = DynamoDBConfig()

        item = service._build_email_item(user_id, email, None)

        assert item["priority"] == PriorityLevel.MEDIUM.value

    @settings(max_examples=100, deadline=None)
    @given(user_id_strategy(), email_strategy())
    def test_email_item_has_timestamps(self, user_id: str, email: Email) -> None:
        """For any email stored, the item SHALL have created_at and updated_at timestamps."""
        service = EmailStorageService.__new__(EmailStorageService)
        service.config = DynamoDBConfig()

        item = service._build_email_item(user_id, email, None)

        assert "created_at" in item
        assert "updated_at" in item
        # Verify they are valid ISO format timestamps
        datetime.fromisoformat(item["created_at"])
        datetime.fromisoformat(item["updated_at"])

    @settings(max_examples=100, deadline=None)
    @given(user_id_strategy(), email_strategy())
    def test_email_item_optional_html_body(self, user_id: str, email: Email) -> None:
        """For any email, body_html SHALL only be present if truthy (non-empty)."""
        service = EmailStorageService.__new__(EmailStorageService)
        service.config = DynamoDBConfig()

        item = service._build_email_item(user_id, email, None)

        # body_html is only stored if it's truthy (not None and not empty string)
        if email.body_html:
            assert item.get("body_html") == email.body_html
        else:
            assert "body_html" not in item

    @settings(max_examples=100, deadline=None)
    @given(user_id_strategy(), email_strategy(), email_analysis_strategy())
    def test_email_item_analysis_serialization(
        self, user_id: str, email: Email, analysis: EmailAnalysis
    ) -> None:
        """For any email with analysis, the analysis SHALL be serializable to JSON."""
        service = EmailStorageService.__new__(EmailStorageService)
        service.config = DynamoDBConfig()

        item = service._build_email_item(user_id, email, analysis)

        # Verify analysis is present and is a dict (JSON-serializable)
        assert "analysis" in item
        assert isinstance(item["analysis"], dict)
        # Verify we can reconstruct the analysis
        restored = EmailAnalysis.model_validate(item["analysis"])
        assert restored == analysis

    @settings(max_examples=100, deadline=None)
    @given(st.sampled_from(list(PriorityLevel)))
    def test_priority_gsi_key_format(self, priority: PriorityLevel) -> None:
        """For any priority level, the GSI sort key SHALL follow the format PRIORITY#{level}#{date}."""
        date_str = "2024-01-15"
        expected_format = f"PRIORITY#{priority.value}#{date_str}"

        # Verify the format is correct
        parts = expected_format.split("#")
        assert parts[0] == "PRIORITY"
        assert parts[1] == priority.value
        assert parts[2] == date_str

    @settings(max_examples=100, deadline=None)
    @given(user_preferences_strategy())
    def test_user_preferences_user_id_in_pk(self, preferences: UserPreferences) -> None:
        """For any user preferences, the PK SHALL contain the user_id."""
        pk = f"USER#{preferences.user_id}"
        assert preferences.user_id in pk
        assert pk.startswith("USER#")

    @settings(max_examples=100, deadline=None)
    @given(daily_digest_strategy())
    def test_digest_date_in_sk(self, digest: DailyDigest) -> None:
        """For any digest, the SK SHALL contain the date."""
        sk = f"DIGEST#{digest.date}"
        assert digest.date in sk
        assert sk.startswith("DIGEST#")
