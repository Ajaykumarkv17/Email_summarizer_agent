"""AgentCore Memory integration for the email agent.

This module implements memory hooks for persisting conversation history
and user preferences using Amazon Bedrock AgentCore Memory.
"""

import logging
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from app.config import settings

logger = logging.getLogger(__name__)


class MemoryEvent(BaseModel):
    """Represents a memory event to be stored."""

    event_type: str = Field(..., description="Type of event (user_message, assistant_message)")
    content: str = Field(..., description="Content of the event")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Event timestamp")
    metadata: dict[str, Any] = Field(default_factory=dict, description="Additional metadata")


class ConversationTurn(BaseModel):
    """Represents a conversation turn."""

    role: str = Field(..., description="Role (user or assistant)")
    content: str = Field(..., description="Message content")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Turn timestamp")


class UserPreferenceMemory(BaseModel):
    """User preferences stored in long-term memory."""

    user_id: str = Field(..., description="User identifier")
    important_senders: list[str] = Field(default_factory=list, description="Important senders")
    priority_keywords: list[str] = Field(default_factory=list, description="Priority keywords")
    sender_weights: dict[str, float] = Field(default_factory=dict, description="Sender weights")
    learned_preferences: dict[str, Any] = Field(
        default_factory=dict, description="Learned preferences"
    )
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="Last update time")


class EmailAgentMemoryService:
    """Service for managing agent memory using AgentCore Memory.

    This service provides:
    - Short-term memory (STM) for conversation history
    - Long-term memory (LTM) for user preferences and learned patterns
    """

    def __init__(
        self,
        memory_id: str | None = None,
        region: str | None = None,
    ):
        """Initialize the memory service.

        Args:
            memory_id: AgentCore Memory resource ID
            region: AWS region for AgentCore
        """
        self.memory_id = memory_id or settings.agentcore_memory_id
        self.region = region or settings.aws_region
        self._session_manager = None
        self._memory_manager = None
        self._initialized = False

        logger.info(f"EmailAgentMemoryService created for memory {self.memory_id}")

    def _ensure_initialized(self) -> None:
        """Ensure the memory service is initialized."""
        if self._initialized:
            return

        if not self.memory_id:
            logger.warning("No memory_id configured, memory features disabled")
            return

        try:
            # Import AgentCore memory modules
            from bedrock_agentcore.memory.session import MemorySessionManager

            self._session_manager = MemorySessionManager(
                memory_id=self.memory_id,
                region_name=self.region,
            )
            self._initialized = True
            logger.info("AgentCore Memory service initialized successfully")
        except ImportError:
            logger.warning("bedrock_agentcore not installed, memory features disabled")
        except Exception as e:
            logger.error(f"Failed to initialize AgentCore Memory: {e}")

    def create_session(self, user_id: str, session_id: str | None = None) -> Any:
        """Create a new memory session for a user.

        Args:
            user_id: User identifier (actor_id)
            session_id: Optional session identifier

        Returns:
            Memory session object or None if not initialized
        """
        self._ensure_initialized()

        if not self._session_manager:
            logger.warning("Memory service not initialized, returning None")
            return None

        try:
            session_id = session_id or f"session_{user_id}_{datetime.utcnow().isoformat()}"
            session = self._session_manager.create_memory_session(
                actor_id=user_id,
                session_id=session_id,
            )
            logger.info(f"Created memory session {session_id} for user {user_id}")
            return session
        except Exception as e:
            logger.error(f"Failed to create memory session: {e}")
            return None

    def add_conversation_turn(
        self,
        session: Any,
        role: str,
        content: str,
    ) -> bool:
        """Add a conversation turn to the session.

        Args:
            session: Memory session object
            role: Message role (user or assistant)
            content: Message content

        Returns:
            True if successful, False otherwise
        """
        if not session:
            return False

        try:
            from bedrock_agentcore.memory.constants import ConversationalMessage, MessageRole

            message_role = MessageRole.USER if role == "user" else MessageRole.ASSISTANT
            session.add_turns(
                messages=[ConversationalMessage(content, message_role)]
            )
            logger.debug(f"Added {role} turn to memory session")
            return True
        except Exception as e:
            logger.error(f"Failed to add conversation turn: {e}")
            return False

    def get_conversation_history(
        self,
        session: Any,
        k: int = 10,
    ) -> list[ConversationTurn]:
        """Get recent conversation history from the session.

        Args:
            session: Memory session object
            k: Number of recent turns to retrieve

        Returns:
            List of conversation turns
        """
        if not session:
            return []

        try:
            turns = session.get_last_k_turns(k=k)
            result = []
            for turn in turns:
                result.append(ConversationTurn(
                    role=turn.get("role", "unknown"),
                    content=turn.get("content", ""),
                    timestamp=datetime.utcnow(),
                ))
            return result
        except Exception as e:
            logger.error(f"Failed to get conversation history: {e}")
            return []

    def search_memories(
        self,
        session: Any,
        query: str,
        top_k: int = 5,
    ) -> list[dict[str, Any]]:
        """Search long-term memories using semantic search.

        Args:
            session: Memory session object
            query: Search query
            top_k: Number of results to return

        Returns:
            List of matching memory records
        """
        if not session:
            return []

        try:
            records = session.search_long_term_memories(
                query=query,
                namespace_prefix="/",
                top_k=top_k,
            )
            return list(records)
        except Exception as e:
            logger.error(f"Failed to search memories: {e}")
            return []

    def save_user_preference(
        self,
        user_id: str,
        preference_key: str,
        preference_value: Any,
    ) -> bool:
        """Save a user preference to long-term memory.

        Args:
            user_id: User identifier
            preference_key: Preference key
            preference_value: Preference value

        Returns:
            True if successful, False otherwise
        """
        # For now, log the preference - actual LTM storage requires
        # semantic memory strategy configuration
        logger.info(f"Saving preference for user {user_id}: {preference_key}={preference_value}")
        return True

    def get_user_preferences(self, user_id: str) -> UserPreferenceMemory:
        """Get user preferences from long-term memory.

        Args:
            user_id: User identifier

        Returns:
            UserPreferenceMemory with user's preferences
        """
        # Return default preferences - actual retrieval requires
        # semantic memory strategy configuration
        return UserPreferenceMemory(user_id=user_id)


class EmailAgentMemoryHook:
    """Hook for integrating AgentCore Memory with Strands Agent.

    This hook implements:
    - on_agent_initialized: Load conversation history
    - on_message_added: Save messages to memory
    - Short-term and long-term memory strategies
    """

    def __init__(
        self,
        memory_service: EmailAgentMemoryService | None = None,
        user_id: str | None = None,
    ):
        """Initialize the memory hook.

        Args:
            memory_service: Memory service instance
            user_id: User identifier for the session
        """
        self.memory_service = memory_service or EmailAgentMemoryService()
        self.user_id = user_id
        self.session = None
        self._conversation_history: list[ConversationTurn] = []

        logger.info("EmailAgentMemoryHook initialized")

    def register_hooks(self, registry: Any) -> None:
        """Register hook callbacks with the agent.

        Args:
            registry: Hook registry from Strands Agent
        """
        try:
            from strands.hooks import (
                AgentInitializedEvent,
                MessageAddedEvent,
                BeforeInvocationEvent,
                AfterInvocationEvent,
            )

            registry.add_callback(AgentInitializedEvent, self.on_agent_initialized)
            registry.add_callback(BeforeInvocationEvent, self.on_before_invocation)
            registry.add_callback(MessageAddedEvent, self.on_message_added)
            registry.add_callback(AfterInvocationEvent, self.on_after_invocation)

            logger.info("Memory hooks registered successfully")
        except ImportError:
            logger.warning("strands.hooks not available, hooks not registered")

    def on_agent_initialized(self, event: Any) -> None:
        """Handle agent initialization - load conversation history.

        Args:
            event: AgentInitializedEvent from Strands
        """
        logger.info("Agent initialized, loading conversation history")

        if self.user_id:
            self.session = self.memory_service.create_session(self.user_id)
            if self.session:
                self._conversation_history = self.memory_service.get_conversation_history(
                    self.session, k=10
                )
                logger.info(f"Loaded {len(self._conversation_history)} conversation turns")

    def on_before_invocation(self, event: Any) -> None:
        """Handle before invocation - prepare context.

        Args:
            event: BeforeInvocationEvent from Strands
        """
        logger.debug("Before invocation hook triggered")

        # Get user_id from invocation state if available
        if hasattr(event, "invocation_state"):
            user_id = event.invocation_state.get("user_id")
            if user_id and user_id != self.user_id:
                self.user_id = user_id
                self.session = self.memory_service.create_session(user_id)

    def on_message_added(self, event: Any) -> None:
        """Handle message added - save to memory.

        Args:
            event: MessageAddedEvent from Strands
        """
        if not self.session:
            return

        try:
            # Extract message details from event
            message = getattr(event, "message", None)
            if not message:
                return

            role = message.get("role", "unknown")
            content = ""

            # Extract content from message
            if "content" in message:
                content_list = message["content"]
                if isinstance(content_list, list):
                    for item in content_list:
                        if isinstance(item, dict) and "text" in item:
                            content += item["text"]
                elif isinstance(content_list, str):
                    content = content_list

            if content:
                self.memory_service.add_conversation_turn(
                    self.session, role, content
                )
                self._conversation_history.append(ConversationTurn(
                    role=role,
                    content=content,
                ))
                logger.debug(f"Saved {role} message to memory")

        except Exception as e:
            logger.error(f"Failed to save message to memory: {e}")

    def on_after_invocation(self, event: Any) -> None:
        """Handle after invocation - finalize memory operations.

        Args:
            event: AfterInvocationEvent from Strands
        """
        logger.debug("After invocation hook triggered")
        # Could be used for batch saving or cleanup

    def get_conversation_context(self, k: int = 5) -> str:
        """Get recent conversation context as a string.

        Args:
            k: Number of recent turns to include

        Returns:
            Formatted conversation context string
        """
        recent_turns = self._conversation_history[-k:] if self._conversation_history else []
        context_parts = []

        for turn in recent_turns:
            role_label = "User" if turn.role == "user" else "Assistant"
            context_parts.append(f"{role_label}: {turn.content}")

        return "\n".join(context_parts)

    def search_relevant_context(self, query: str, top_k: int = 3) -> list[str]:
        """Search for relevant context from long-term memory.

        Args:
            query: Search query
            top_k: Number of results

        Returns:
            List of relevant context strings
        """
        if not self.session:
            return []

        records = self.memory_service.search_memories(self.session, query, top_k)
        return [str(record) for record in records]


# Singleton instance
_memory_service: EmailAgentMemoryService | None = None


def get_memory_service() -> EmailAgentMemoryService:
    """Get or create the singleton memory service instance."""
    global _memory_service
    if _memory_service is None:
        _memory_service = EmailAgentMemoryService()
    return _memory_service
