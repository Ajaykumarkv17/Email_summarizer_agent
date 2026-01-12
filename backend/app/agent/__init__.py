"""Email agent package."""

from app.agent.email_agent import (
    EmailAgentService,
    EmailAnalysisResult,
    EmailClassificationResult,
    EmailRecommendationResult,
    analyze_email,
    classify_priority,
    generate_recommendation,
    get_email_agent_service,
)
from app.agent.memory_hook import (
    ConversationTurn,
    EmailAgentMemoryHook,
    EmailAgentMemoryService,
    MemoryEvent,
    UserPreferenceMemory,
    get_memory_service,
)
from app.agent.priority_classifier import (
    ClassificationResult,
    PriorityClassifier,
    PriorityFactors,
    get_priority_classifier,
)

# Note: runtime module is imported separately for AgentCore deployment
# from app.agent.runtime import app, invoke

__all__ = [
    "EmailAgentService",
    "EmailAnalysisResult",
    "EmailClassificationResult",
    "EmailRecommendationResult",
    "analyze_email",
    "classify_priority",
    "generate_recommendation",
    "get_email_agent_service",
    "ConversationTurn",
    "EmailAgentMemoryHook",
    "EmailAgentMemoryService",
    "MemoryEvent",
    "UserPreferenceMemory",
    "get_memory_service",
    "ClassificationResult",
    "PriorityClassifier",
    "PriorityFactors",
    "get_priority_classifier",
]
