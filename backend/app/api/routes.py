"""API routes for the email agent backend."""

from datetime import datetime, timedelta
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.dependencies import CurrentUserId
from app.config import settings
from app.models import (
    ChatRequest,
    ChatResponse,
    DigestResponse,
    EmailDetailResponse,
    EmailListResponse,
    EmailWithAnalysis,
    PriorityLevel,
    PriorityUpdateRequest,
    SyncResponse,
)
from app.storage.dynamodb_service import DynamoDBConfig, EmailStorageService


# Create router
router = APIRouter(prefix="/api", tags=["email-agent"])


def get_storage_service() -> EmailStorageService:
    """Dependency to get EmailStorageService instance.
    
    Returns:
        Configured EmailStorageService instance.
    """
    config = DynamoDBConfig(
        emails_table=settings.dynamodb_emails_table,
        preferences_table=settings.dynamodb_preferences_table,
        digests_table=settings.dynamodb_digests_table,
        region=settings.aws_region,
    )
    return EmailStorageService(config)


# Type aliases for dependency injection
StorageService = Annotated[EmailStorageService, Depends(get_storage_service)]


def _convert_dynamodb_item_to_email_with_analysis(item: dict) -> EmailWithAnalysis:
    """Convert a DynamoDB item to EmailWithAnalysis model.
    
    Args:
        item: DynamoDB item dictionary
    
    Returns:
        EmailWithAnalysis model instance
    """
    from app.models import (
        Email,
        EmailAnalysis,
        EmailMetadata,
    )
    
    # Build EmailMetadata
    metadata = EmailMetadata(
        message_id=item.get("message_id", ""),
        thread_id=item.get("thread_id", ""),
        sender=item.get("sender", ""),
        sender_name=item.get("sender_name", ""),
        recipients=item.get("recipients", []),
        subject=item.get("subject", ""),
        date=datetime.fromisoformat(item.get("date", datetime.utcnow().isoformat())),
        labels=item.get("labels", []),
        snippet=item.get("snippet", ""),
        has_attachments=item.get("has_attachments", False),
    )
    
    # Build Email
    email = Email(
        metadata=metadata,
        body_plain=item.get("body_plain", ""),
        body_html=item.get("body_html"),
        attachments=item.get("attachments", []),
    )
    
    # Build EmailAnalysis if present
    analysis = None
    if "analysis" in item and item["analysis"]:
        analysis = EmailAnalysis.model_validate(item["analysis"])
    
    return EmailWithAnalysis(email=email, analysis=analysis)


@router.get("/emails", response_model=EmailListResponse)
async def list_emails(
    user_id: CurrentUserId,
    storage: StorageService,
    page: int = Query(default=1, ge=1, description="Page number (1-indexed)"),
    page_size: int = Query(default=20, ge=1, le=100, description="Items per page"),
    priority: Optional[str] = Query(default=None, description="Filter by priority level"),
    start_date: Optional[str] = Query(default=None, description="Start date (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(default=None, description="End date (YYYY-MM-DD)"),
) -> EmailListResponse:
    """List emails with pagination and optional priority filter.
    
    Emails are sorted by priority (Critical > High > Medium > Low) and then by date (newest first).
    
    Args:
        user_id: Authenticated user ID from token
        storage: Storage service instance
        page: Page number (1-indexed)
        page_size: Number of items per page
        priority: Optional priority filter (critical, high, medium, low)
        start_date: Optional start date filter
        end_date: Optional end date filter
    
    Returns:
        EmailListResponse containing paginated emails
    
    Raises:
        HTTPException: 400 if invalid priority level provided
    """
    # Validate priority if provided
    priority_level = None
    if priority:
        try:
            priority_level = PriorityLevel(priority.lower())
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid priority level: {priority}. Must be one of: critical, high, medium, low"
            )
    
    # Set default date range if not provided (last 30 days)
    if not start_date:
        start_date = (datetime.utcnow() - timedelta(days=30)).strftime("%Y-%m-%d")
    if not end_date:
        end_date = datetime.utcnow().strftime("%Y-%m-%d")
    
    # Query emails based on filters
    if priority_level:
        # Query by priority using GSI
        items, next_key = await storage.get_emails_by_priority(
            user_id=user_id,
            priority=priority_level,
            limit=page_size * page,  # Fetch enough for pagination
        )
    else:
        # Query by date range
        items, next_key = await storage.get_emails_by_date_range(
            user_id=user_id,
            start_date=start_date,
            end_date=end_date,
            limit=page_size * page,  # Fetch enough for pagination
        )
    
    # Sort by priority (Critical > High > Medium > Low) then by date (newest first)
    priority_order = {
        PriorityLevel.CRITICAL.value: 0,
        PriorityLevel.HIGH.value: 1,
        PriorityLevel.MEDIUM.value: 2,
        PriorityLevel.LOW.value: 3,
    }
    
    sorted_items = sorted(
        items,
        key=lambda x: (
            priority_order.get(x.get("priority", "medium"), 2),
            -datetime.fromisoformat(x.get("date", "1970-01-01T00:00:00")).timestamp()
        )
    )
    
    # Apply pagination
    start_idx = (page - 1) * page_size
    end_idx = start_idx + page_size
    paginated_items = sorted_items[start_idx:end_idx]
    
    # Convert to EmailWithAnalysis models
    emails = [_convert_dynamodb_item_to_email_with_analysis(item) for item in paginated_items]
    
    # Determine if there are more pages
    has_more = len(sorted_items) > end_idx or next_key is not None
    
    return EmailListResponse(
        emails=emails,
        total=len(sorted_items),  # This is an estimate for the current query
        page=page,
        page_size=page_size,
        has_more=has_more,
    )



@router.get("/emails/{email_id}", response_model=EmailDetailResponse)
async def get_email_detail(
    email_id: str,
    user_id: CurrentUserId,
    storage: StorageService,
) -> EmailDetailResponse:
    """Get email details with AI analysis.
    
    Args:
        email_id: Email message ID
        user_id: Authenticated user ID from token
        storage: Storage service instance
    
    Returns:
        EmailDetailResponse with email content, summary, recommendations, and action items
    
    Raises:
        HTTPException: 404 if email not found
    """
    # Email ID format: {date}#{message_id}
    # We need to extract date and message_id
    parts = email_id.split("#")
    if len(parts) != 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid email_id format. Expected: {date}#{message_id}"
        )
    
    date, message_id = parts
    
    # Get email from storage
    item = await storage.get_email_by_id(user_id=user_id, date=date, message_id=message_id)
    
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Email not found: {email_id}"
        )
    
    # Convert to EmailWithAnalysis
    email_with_analysis = _convert_dynamodb_item_to_email_with_analysis(item)
    
    # Build response
    from app.models import ActionItem, Recommendation
    
    summary = {}
    recommendations = []
    action_items = []
    priority = PriorityLevel.MEDIUM
    
    if email_with_analysis.analysis:
        if email_with_analysis.analysis.summary:
            summary = email_with_analysis.analysis.summary.model_dump()
        recommendations = email_with_analysis.analysis.recommendations
        action_items = email_with_analysis.analysis.action_items
        priority = email_with_analysis.analysis.priority
    
    return EmailDetailResponse(
        email=email_with_analysis.email.model_dump(),
        summary=summary,
        recommendations=recommendations,
        action_items=action_items,
        priority=priority,
    )


@router.get("/digest", response_model=DigestResponse)
async def get_daily_digest(
    user_id: CurrentUserId,
    storage: StorageService,
    date: Optional[str] = Query(default=None, description="Digest date (YYYY-MM-DD)"),
) -> DigestResponse:
    """Get daily email digest.
    
    Args:
        user_id: Authenticated user ID from token
        storage: Storage service instance
        date: Optional date for digest (defaults to today)
    
    Returns:
        DigestResponse with daily summary
    
    Raises:
        HTTPException: 404 if digest not found
    """
    from app.models import DailyDigest
    
    # Use today's date if not provided
    if not date:
        date = datetime.utcnow().strftime("%Y-%m-%d")
    
    # Get digest from storage
    digest_item = await storage.get_digest(user_id=user_id, date=date)
    
    if not digest_item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Digest not found for date: {date}"
        )
    
    # Convert to DailyDigest model
    digest = DailyDigest.model_validate(digest_item)
    
    return DigestResponse(
        date=date,
        total_emails=digest.total_emails,
        by_priority=digest.by_priority.model_dump() if digest.by_priority else {},
        top_action_items=[item.model_dump() for item in digest.top_action_items],
        key_recommendations=[rec.model_dump() for rec in digest.key_recommendations],
        summary=digest.summary,
    )


@router.post("/chat", response_model=ChatResponse)
async def chat_with_agent(
    request: ChatRequest,
    user_id: CurrentUserId,
) -> ChatResponse:
    """Chat with the email agent.
    
    Args:
        request: Chat request with message and optional session_id
        user_id: Authenticated user ID from token
    
    Returns:
        ChatResponse with agent response and session_id
    
    Raises:
        HTTPException: 500 if agent interaction fails
    """
    from app.agent.email_agent import EmailAgentService
    
    # Initialize agent service
    agent_service = EmailAgentService(
        memory_id=settings.agentcore_memory_id,
        region=settings.aws_region,
    )
    
    # Generate session_id if not provided
    session_id = request.session_id or f"{user_id}_{datetime.utcnow().timestamp()}"
    
    try:
        # Chat with agent
        response_text = await agent_service.chat(
            user_id=user_id,
            message=request.message,
            session_id=session_id,
        )
        
        return ChatResponse(
            response=response_text,
            session_id=session_id,
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Agent interaction failed: {str(e)}"
        )


@router.post("/emails/{email_id}/priority")
async def update_email_priority(
    email_id: str,
    request: PriorityUpdateRequest,
    user_id: CurrentUserId,
    storage: StorageService,
) -> dict:
    """Update email priority (user feedback).
    
    Args:
        email_id: Email message ID
        request: Priority update request
        user_id: Authenticated user ID from token
        storage: Storage service instance
    
    Returns:
        Success message
    
    Raises:
        HTTPException: 400 if invalid email_id format, 404 if email not found
    """
    from app.agent.priority_classifier import PriorityClassifier
    
    # Parse email_id
    parts = email_id.split("#")
    if len(parts) != 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid email_id format. Expected: {date}#{message_id}"
        )
    
    date, message_id = parts
    
    # Update priority in storage
    success = await storage.update_email_priority(
        user_id=user_id,
        date=date,
        message_id=message_id,
        new_priority=request.priority,
    )
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Email not found: {email_id}"
        )
    
    # Trigger learning from feedback
    try:
        classifier = PriorityClassifier(
            memory_client=None,  # Will be initialized internally
            memory_id=settings.agentcore_memory_id,
        )
        await classifier.learn_from_feedback(
            email_id=message_id,
            user_id=user_id,
            assigned_priority=request.priority,
        )
    except Exception:
        # Learning is best-effort, don't fail the request
        pass
    
    return {"success": True, "message": "Priority updated successfully"}


@router.post("/sync", response_model=SyncResponse)
async def sync_emails(
    user_id: CurrentUserId,
    storage: StorageService,
) -> SyncResponse:
    """Trigger email sync from Gmail.
    
    Args:
        user_id: Authenticated user ID from token
        storage: Storage service instance
    
    Returns:
        SyncResponse with sync status
    
    Raises:
        HTTPException: 500 if sync fails
    """
    from app.gmail.service import GmailService
    from app.agent.email_agent import EmailAgentService
    
    try:
        # Initialize services
        gmail_service = GmailService(credentials_manager=None)  # Will use stored credentials
        agent_service = EmailAgentService(
            memory_id=settings.agentcore_memory_id,
            region=settings.aws_region,
        )
        
        # Fetch emails from Gmail
        emails = await gmail_service.fetch_emails(user_id=user_id, max_results=50)
        
        # Process and store each email
        emails_synced = 0
        for email in emails:
            # Analyze email
            analysis = await agent_service.process_email(email=email, user_id=user_id)
            
            # Store email with analysis
            await storage.store_email(user_id=user_id, email=email, analysis=analysis)
            emails_synced += 1
        
        return SyncResponse(
            success=True,
            emails_synced=emails_synced,
            message=f"Successfully synced {emails_synced} emails",
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Email sync failed: {str(e)}"
        )
