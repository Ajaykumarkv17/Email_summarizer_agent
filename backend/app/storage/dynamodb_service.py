"""DynamoDB storage service for email agent data."""

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Optional

import boto3
from boto3.dynamodb.conditions import Attr, Key

from app.models import (
    DailyDigest,
    Email,
    EmailAnalysis,
    PriorityBreakdown,
    PriorityLevel,
    UserPreferences,
)


@dataclass
class DynamoDBConfig:
    """Configuration for DynamoDB tables."""

    emails_table: str = "email-agent-emails-dev"
    preferences_table: str = "email-agent-preferences-dev"
    digests_table: str = "email-agent-digests-dev"
    region: str = "us-west-2"


class EmailStorageService:
    """Service for storing and retrieving email data from DynamoDB."""

    def __init__(self, config: Optional[DynamoDBConfig] = None):
        """Initialize the storage service.

        Args:
            config: DynamoDB configuration. Uses defaults if not provided.
        """
        self.config = config or DynamoDBConfig()
        self.dynamodb = boto3.resource("dynamodb", region_name=self.config.region)
        self.emails_table = self.dynamodb.Table(self.config.emails_table)
        self.preferences_table = self.dynamodb.Table(self.config.preferences_table)
        self.digests_table = self.dynamodb.Table(self.config.digests_table)

    def _build_email_item(
        self, user_id: str, email: Email, analysis: Optional[EmailAnalysis] = None
    ) -> dict[str, Any]:
        """Build a DynamoDB item from an Email object.

        Args:
            user_id: User identifier
            email: Email object to store
            analysis: Optional analysis results

        Returns:
            DynamoDB item dictionary
        """
        date_str = email.metadata.date.strftime("%Y-%m-%d")
        priority = analysis.priority.value if analysis else PriorityLevel.MEDIUM.value
        now = datetime.utcnow().isoformat()

        item: dict[str, Any] = {
            "PK": f"USER#{user_id}",
            "SK": f"EMAIL#{date_str}#{email.metadata.message_id}",
            "GSI1PK": f"USER#{user_id}",
            "GSI1SK": f"PRIORITY#{priority}#{date_str}",
            "message_id": email.metadata.message_id,
            "thread_id": email.metadata.thread_id,
            "sender": email.metadata.sender,
            "sender_name": email.metadata.sender_name,
            "recipients": email.metadata.recipients,
            "subject": email.metadata.subject,
            "date": email.metadata.date.isoformat(),
            "labels": email.metadata.labels,
            "body_plain": email.body_plain,
            "snippet": email.metadata.snippet,
            "has_attachments": email.metadata.has_attachments,
            "priority": priority,
            "created_at": now,
            "updated_at": now,
        }

        if email.body_html:
            item["body_html"] = email.body_html

        if email.attachments:
            item["attachments"] = email.attachments

        if analysis:
            item["analysis"] = analysis.model_dump(mode="json")

        return item


    async def store_email(
        self, user_id: str, email: Email, analysis: Optional[EmailAnalysis] = None
    ) -> bool:
        """Store an email with optional analysis to DynamoDB.

        Args:
            user_id: User identifier
            email: Email object to store
            analysis: Optional analysis results

        Returns:
            True if successful
        """
        item = self._build_email_item(user_id, email, analysis)
        self.emails_table.put_item(Item=item)
        return True

    async def get_emails_by_date_range(
        self,
        user_id: str,
        start_date: str,
        end_date: str,
        limit: int = 100,
        last_evaluated_key: Optional[dict[str, Any]] = None,
    ) -> tuple[list[dict[str, Any]], Optional[dict[str, Any]]]:
        """Query emails within a date range.

        Args:
            user_id: User identifier
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)
            limit: Maximum number of items to return
            last_evaluated_key: Pagination key from previous query

        Returns:
            Tuple of (list of email items, pagination key for next page)
        """
        query_params: dict[str, Any] = {
            "KeyConditionExpression": Key("PK").eq(f"USER#{user_id}")
            & Key("SK").between(f"EMAIL#{start_date}", f"EMAIL#{end_date}~"),
            "Limit": limit,
        }

        if last_evaluated_key:
            query_params["ExclusiveStartKey"] = last_evaluated_key

        response = self.emails_table.query(**query_params)
        items = response.get("Items", [])
        next_key = response.get("LastEvaluatedKey")

        return items, next_key

    async def get_emails_by_priority(
        self,
        user_id: str,
        priority: PriorityLevel,
        limit: int = 50,
        last_evaluated_key: Optional[dict[str, Any]] = None,
    ) -> tuple[list[dict[str, Any]], Optional[dict[str, Any]]]:
        """Query emails by priority using GSI.

        Args:
            user_id: User identifier
            priority: Priority level to filter by
            limit: Maximum number of items to return
            last_evaluated_key: Pagination key from previous query

        Returns:
            Tuple of (list of email items, pagination key for next page)
        """
        query_params: dict[str, Any] = {
            "IndexName": "GSI1",
            "KeyConditionExpression": Key("GSI1PK").eq(f"USER#{user_id}")
            & Key("GSI1SK").begins_with(f"PRIORITY#{priority.value}"),
            "Limit": limit,
        }

        if last_evaluated_key:
            query_params["ExclusiveStartKey"] = last_evaluated_key

        response = self.emails_table.query(**query_params)
        items = response.get("Items", [])
        next_key = response.get("LastEvaluatedKey")

        return items, next_key


    async def get_email_by_id(
        self, user_id: str, date: str, message_id: str
    ) -> Optional[dict[str, Any]]:
        """Get a single email by ID.

        Args:
            user_id: User identifier
            date: Email date (YYYY-MM-DD)
            message_id: Gmail message ID

        Returns:
            Email item if found, None otherwise
        """
        response = self.emails_table.get_item(
            Key={"PK": f"USER#{user_id}", "SK": f"EMAIL#{date}#{message_id}"}
        )
        return response.get("Item")

    async def update_email_priority(
        self, user_id: str, date: str, message_id: str, new_priority: PriorityLevel
    ) -> bool:
        """Update email priority (user feedback).

        Args:
            user_id: User identifier
            date: Email date (YYYY-MM-DD)
            message_id: Gmail message ID
            new_priority: New priority level

        Returns:
            True if successful
        """
        self.emails_table.update_item(
            Key={"PK": f"USER#{user_id}", "SK": f"EMAIL#{date}#{message_id}"},
            UpdateExpression="SET priority = :p, GSI1SK = :gsi, updated_at = :u",
            ExpressionAttributeValues={
                ":p": new_priority.value,
                ":gsi": f"PRIORITY#{new_priority.value}#{date}",
                ":u": datetime.utcnow().isoformat(),
            },
        )
        return True

    async def delete_email(self, user_id: str, date: str, message_id: str) -> bool:
        """Delete an email from storage.

        Args:
            user_id: User identifier
            date: Email date (YYYY-MM-DD)
            message_id: Gmail message ID

        Returns:
            True if successful
        """
        self.emails_table.delete_item(
            Key={"PK": f"USER#{user_id}", "SK": f"EMAIL#{date}#{message_id}"}
        )
        return True


    # User Preferences Methods

    async def store_user_preferences(self, preferences: UserPreferences) -> bool:
        """Store or update user preferences.

        Args:
            preferences: User preferences object

        Returns:
            True if successful
        """
        now = datetime.utcnow().isoformat()
        item: dict[str, Any] = {
            "PK": f"USER#{preferences.user_id}",
            "SK": "PREF#general",
            "user_id": preferences.user_id,
            "important_senders": preferences.important_senders,
            "priority_keywords": preferences.priority_keywords,
            "sender_weights": preferences.sender_weights,
            "response_preferences": preferences.response_preferences,
            "default_priority": preferences.default_priority.value,
            "updated_at": now,
        }

        if preferences.created_at:
            item["created_at"] = preferences.created_at.isoformat()
        else:
            item["created_at"] = now

        self.preferences_table.put_item(Item=item)
        return True

    async def get_user_preferences(self, user_id: str) -> Optional[UserPreferences]:
        """Get user preferences.

        Args:
            user_id: User identifier

        Returns:
            UserPreferences if found, None otherwise
        """
        response = self.preferences_table.get_item(
            Key={"PK": f"USER#{user_id}", "SK": "PREF#general"}
        )
        item = response.get("Item")

        if not item:
            return None

        return UserPreferences(
            user_id=item.get("user_id", user_id),
            important_senders=item.get("important_senders", []),
            priority_keywords=item.get("priority_keywords", []),
            sender_weights=item.get("sender_weights", {}),
            response_preferences=item.get("response_preferences", {}),
            default_priority=PriorityLevel(item.get("default_priority", "medium")),
            created_at=datetime.fromisoformat(item["created_at"])
            if item.get("created_at")
            else None,
            updated_at=datetime.fromisoformat(item["updated_at"])
            if item.get("updated_at")
            else None,
        )

    async def update_sender_weight(
        self, user_id: str, sender: str, weight: float
    ) -> bool:
        """Update a single sender's weight in preferences.

        Args:
            user_id: User identifier
            sender: Sender email address
            weight: New weight value (0.0 to 1.0)

        Returns:
            True if successful
        """
        self.preferences_table.update_item(
            Key={"PK": f"USER#{user_id}", "SK": "PREF#general"},
            UpdateExpression="SET sender_weights.#sender = :w, updated_at = :u",
            ExpressionAttributeNames={"#sender": sender},
            ExpressionAttributeValues={
                ":w": str(weight),  # DynamoDB stores as Decimal, use string for precision
                ":u": datetime.utcnow().isoformat(),
            },
        )
        return True


    # Digest Methods

    async def store_digest(self, user_id: str, digest: DailyDigest) -> bool:
        """Store a daily digest.

        Args:
            user_id: User identifier
            digest: Daily digest object

        Returns:
            True if successful
        """
        item: dict[str, Any] = {
            "PK": f"USER#{user_id}",
            "SK": f"DIGEST#{digest.date}",
            "date": digest.date,
            "total_emails": digest.total_emails,
            "by_priority": digest.by_priority.model_dump(),
            "top_action_items": [ai.model_dump(mode="json") for ai in digest.top_action_items],
            "key_recommendations": [r.model_dump(mode="json") for r in digest.key_recommendations],
            "summary": digest.summary,
            "created_at": digest.created_at.isoformat(),
        }

        self.digests_table.put_item(Item=item)
        return True

    async def get_digest(self, user_id: str, date: str) -> Optional[DailyDigest]:
        """Get digest for a specific date.

        Args:
            user_id: User identifier
            date: Digest date (YYYY-MM-DD)

        Returns:
            DailyDigest if found, None otherwise
        """
        response = self.digests_table.get_item(
            Key={"PK": f"USER#{user_id}", "SK": f"DIGEST#{date}"}
        )
        item = response.get("Item")

        if not item:
            return None

        from app.models import ActionItem, Recommendation

        return DailyDigest(
            date=item.get("date", date),
            total_emails=int(item.get("total_emails", 0)),
            by_priority=PriorityBreakdown(**item.get("by_priority", {})),
            top_action_items=[
                ActionItem(**ai) for ai in item.get("top_action_items", [])
            ],
            key_recommendations=[
                Recommendation(**r) for r in item.get("key_recommendations", [])
            ],
            summary=item.get("summary", ""),
            created_at=datetime.fromisoformat(item["created_at"])
            if item.get("created_at")
            else datetime.utcnow(),
        )

    async def get_digests_by_date_range(
        self,
        user_id: str,
        start_date: str,
        end_date: str,
        limit: int = 30,
    ) -> list[DailyDigest]:
        """Get digests within a date range.

        Args:
            user_id: User identifier
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)
            limit: Maximum number of digests to return

        Returns:
            List of DailyDigest objects
        """
        response = self.digests_table.query(
            KeyConditionExpression=Key("PK").eq(f"USER#{user_id}")
            & Key("SK").between(f"DIGEST#{start_date}", f"DIGEST#{end_date}~"),
            Limit=limit,
        )

        digests = []
        for item in response.get("Items", []):
            from app.models import ActionItem, Recommendation

            digests.append(
                DailyDigest(
                    date=item.get("date", ""),
                    total_emails=int(item.get("total_emails", 0)),
                    by_priority=PriorityBreakdown(**item.get("by_priority", {})),
                    top_action_items=[
                        ActionItem(**ai) for ai in item.get("top_action_items", [])
                    ],
                    key_recommendations=[
                        Recommendation(**r) for r in item.get("key_recommendations", [])
                    ],
                    summary=item.get("summary", ""),
                    created_at=datetime.fromisoformat(item["created_at"])
                    if item.get("created_at")
                    else datetime.utcnow(),
                )
            )

        return digests

    async def delete_digest(self, user_id: str, date: str) -> bool:
        """Delete a digest.

        Args:
            user_id: User identifier
            date: Digest date (YYYY-MM-DD)

        Returns:
            True if successful
        """
        self.digests_table.delete_item(
            Key={"PK": f"USER#{user_id}", "SK": f"DIGEST#{date}"}
        )
        return True
