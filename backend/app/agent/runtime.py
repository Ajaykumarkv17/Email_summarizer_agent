"""AgentCore Runtime wrapper for the email agent.

This module provides the BedrockAgentCoreApp wrapper for deploying
the email agent to Amazon Bedrock AgentCore Runtime.

Requirements: 9.1, 9.2, 9.3
"""

import logging
import os
from datetime import datetime
from typing import Any

from bedrock_agentcore.runtime import BedrockAgentCoreApp
from strands import Agent
from strands.models.bedrock import BedrockModel

from app.agent.email_agent import (
    EMAIL_AGENT_SYSTEM_PROMPT,
    EmailAgentService,
    analyze_email,
    classify_priority,
    generate_recommendation,
)
from app.agent.memory_hook import EmailAgentMemoryHook, EmailAgentMemoryService

logger = logging.getLogger(__name__)

# Environment configuration
MEMORY_ID = os.getenv("AGENTCORE_MEMORY_ID", os.getenv("MEMORY_ID", ""))
AWS_REGION = os.getenv("AWS_REGION", "us-west-2")
BEDROCK_MODEL_ID = os.getenv("BEDROCK_MODEL_ID", "amazon.nova-pro-v1:0")

# Initialize the BedrockAgentCoreApp
app = BedrockAgentCoreApp()

# Initialize memory service if MEMORY_ID is configured
memory_service = EmailAgentMemoryService(
    memory_id=MEMORY_ID,
    region=AWS_REGION,
) if MEMORY_ID else None

# Initialize the Strands Agent with tools
model = BedrockModel(
    model_id=BEDROCK_MODEL_ID,
    region_name=AWS_REGION,
)

# Create memory hook if memory service is available
memory_hook = EmailAgentMemoryHook(
    memory_service=memory_service,
) if memory_service else None

# Initialize agent with or without memory hooks
agent = Agent(
    model=model,
    system_prompt=EMAIL_AGENT_SYSTEM_PROMPT,
    tools=[analyze_email, classify_priority, generate_recommendation],
)

# Initialize EmailAgentService for complex operations
email_agent_service = EmailAgentService(
    model_id=BEDROCK_MODEL_ID,
    region=AWS_REGION,
)


def _handle_chat_action(payload: dict[str, Any], context: Any) -> dict[str, Any]:
    """Handle chat action - conversational interaction with the agent.

    Args:
        payload: Request payload containing prompt and optional session_id
        context: AgentCore context with session information

    Returns:
        Response dictionary with agent response
    """
    prompt = payload.get("prompt", "Hello! How can I help you with your emails?")
    user_id = payload.get("user_id", "default_user")
    session_id = payload.get("session_id")

    # Get session_id from context if available
    if hasattr(context, "session_id") and context.session_id:
        session_id = context.session_id

    logger.info(f"Chat action: user={user_id}, session={session_id}")

    # Update memory hook with user context if available
    if memory_hook:
        memory_hook.user_id = user_id

    # Invoke the agent
    result = agent(prompt)

    # Extract response text
    response_text = ""
    if hasattr(result, "message"):
        message = result.message
        if isinstance(message, dict) and "content" in message:
            content = message["content"]
            if isinstance(content, list) and len(content) > 0:
                first_content = content[0]
                if isinstance(first_content, dict) and "text" in first_content:
                    response_text = first_content["text"]
                elif isinstance(first_content, str):
                    response_text = first_content
            elif isinstance(content, str):
                response_text = content
        elif isinstance(message, str):
            response_text = message

    return {
        "response": response_text,
        "session_id": session_id or "default",
        "action": "chat",
    }


def _handle_analyze_action(payload: dict[str, Any], context: Any) -> dict[str, Any]:
    """Handle analyze action - analyze a single email.

    Args:
        payload: Request payload containing email data
        context: AgentCore context

    Returns:
        Response dictionary with analysis results
    """
    email_id = payload.get("email_id", "")
    sender = payload.get("sender", "")
    subject = payload.get("subject", "")
    body = payload.get("body", "")
    received_at = payload.get("received_at", datetime.utcnow().isoformat())
    user_preferences = payload.get("user_preferences")

    logger.info(f"Analyze action: email_id={email_id}")

    if not email_id or not sender or not subject:
        return {
            "error": "Missing required fields: email_id, sender, subject",
            "action": "analyze",
        }

    try:
        # Use EmailAgentService for comprehensive analysis
        analysis = email_agent_service.analyze_single_email(
            email_id=email_id,
            sender=sender,
            subject=subject,
            body=body,
            received_at=received_at,
            user_preferences=user_preferences,
        )

        return {
            "email_id": email_id,
            "analysis": analysis.model_dump(),
            "action": "analyze",
        }
    except Exception as e:
        logger.error(f"Analysis failed for email {email_id}: {e}")
        return {
            "error": f"Analysis failed: {str(e)}",
            "email_id": email_id,
            "action": "analyze",
        }


def _handle_digest_action(payload: dict[str, Any], context: Any) -> dict[str, Any]:
    """Handle digest action - generate daily email digest.

    Args:
        payload: Request payload containing emails list and date
        context: AgentCore context

    Returns:
        Response dictionary with digest results
    """
    emails = payload.get("emails", [])
    date = payload.get("date", datetime.utcnow().strftime("%Y-%m-%d"))
    user_preferences = payload.get("user_preferences")

    logger.info(f"Digest action: date={date}, email_count={len(emails)}")

    if not emails:
        return {
            "date": date,
            "total_emails": 0,
            "by_priority": {
                "critical": 0,
                "high": 0,
                "medium": 0,
                "low": 0,
            },
            "top_action_items": [],
            "key_recommendations": [],
            "summary": "No emails to summarize for today.",
            "action": "digest",
        }

    try:
        # Use EmailAgentService for digest generation
        digest = email_agent_service.generate_daily_digest(
            emails=emails,
            date=date,
            user_preferences=user_preferences,
        )

        return {
            "date": digest.date,
            "total_emails": digest.total_emails,
            "by_priority": digest.by_priority.model_dump(),
            "top_action_items": [item.model_dump() for item in digest.top_action_items],
            "key_recommendations": [rec.model_dump() for rec in digest.key_recommendations],
            "summary": digest.summary,
            "action": "digest",
        }
    except Exception as e:
        logger.error(f"Digest generation failed: {e}")
        return {
            "error": f"Digest generation failed: {str(e)}",
            "date": date,
            "action": "digest",
        }


@app.entrypoint
def invoke(payload: dict[str, Any], context: Any) -> dict[str, Any]:
    """Main entry point for AgentCore Runtime.

    This function handles incoming requests and routes them to the appropriate
    action handler based on the 'action' field in the payload.

    Supported actions:
    - chat: Conversational interaction with the email agent
    - analyze: Analyze a single email for priority, recommendations, etc.
    - digest: Generate a daily email digest from a list of emails

    Args:
        payload: Request payload containing:
            - action: Action type (chat, analyze, digest)
            - prompt: User message (for chat action)
            - email_id, sender, subject, body: Email data (for analyze action)
            - emails, date: Email list and date (for digest action)
            - user_id: Optional user identifier
            - session_id: Optional session identifier
        context: AgentCore context with session and runtime information

    Returns:
        Response dictionary with action-specific results

    Requirements: 9.1, 9.2, 9.3
    """
    action = payload.get("action", "chat")

    logger.info(f"AgentCore invoke: action={action}")

    # Route to appropriate handler
    if action == "chat":
        return _handle_chat_action(payload, context)
    elif action == "analyze":
        return _handle_analyze_action(payload, context)
    elif action == "digest":
        return _handle_digest_action(payload, context)
    else:
        return {
            "error": f"Unknown action: {action}. Supported actions: chat, analyze, digest",
            "action": action,
        }


# Run the app when executed directly
if __name__ == "__main__":
    app.run()
