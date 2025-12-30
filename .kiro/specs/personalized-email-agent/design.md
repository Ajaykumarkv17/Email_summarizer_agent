# Design Document: Personalized Email Agent Assistant

## Overview

The Personalized Email Agent Assistant is an AI-powered application that helps users manage their Gmail inbox by providing intelligent analysis, recommendations, and priority classification. The system leverages Amazon Bedrock's Nova Pro model through the Strands Agents framework, deployed on AgentCore Runtime with persistent memory for personalization.

### Key Design Decisions

1. **Strands Agents Framework**: Chosen for its native integration with Amazon Bedrock and AgentCore, providing a clean abstraction for building AI agents with tools and memory
2. **AgentCore Runtime**: Provides managed, scalable deployment with built-in session management and observability
3. **AgentCore Memory**: Enables both short-term (conversation) and long-term (semantic) memory for personalization
4. **FastAPI Backend**: High-performance async Python framework that integrates well with the agent ecosystem
5. **Next.js Frontend**: Modern React framework with server-side rendering for optimal performance
6. **Amazon DynamoDB**: Fast, scalable NoSQL database for email data with efficient query patterns and built-in encryption

## Architecture

```mermaid
flowchart TB
    subgraph Frontend["Frontend (Next.js)"]
        UI[Web Interface]
        Auth_UI[Auth Components]
    end

    subgraph Backend["Backend (FastAPI)"]
        API[REST API]
        Gmail_Svc[Gmail Service]
        Auth_Svc[Auth Service]
    end

    subgraph Agent_Layer["Agent Layer (Strands + AgentCore)"]
        Email_Agent[Email Agent]
        Rec_Engine[Recommendation Engine]
        Priority_Class[Priority Classifier]
    end

    subgraph AWS_Services["AWS Services"]
        Cognito[Amazon Cognito]
        Bedrock[Amazon Bedrock<br/>Nova Pro]
        AgentCore_RT[AgentCore Runtime]
        AgentCore_Mem[AgentCore Memory]
        DynamoDB[Amazon DynamoDB]
    end

    subgraph External["External Services"]
        Gmail_API[Gmail API]
        Google_OAuth[Google OAuth]
    end

    UI --> API
    Auth_UI --> Auth_Svc
    Auth_Svc --> Cognito
    Auth_Svc --> Google_OAuth
    
    API --> Gmail_Svc
    Gmail_Svc --> Gmail_API
    Gmail_Svc --> DynamoDB
    
    API --> Email_Agent
    Email_Agent --> Bedrock
    Email_Agent --> AgentCore_Mem
    Email_Agent --> Rec_Engine
    Email_Agent --> Priority_Class
    
    AgentCore_RT --> Email_Agent
```

## Components and Interfaces

### 1. Authentication Service

Handles user authentication through Google OAuth and Amazon Cognito integration.

```python
# auth/service.py
from dataclasses import dataclass
from typing import Optional
import boto3

@dataclass
class AuthTokens:
    access_token: str
    refresh_token: str
    id_token: str
    expires_in: int
    gmail_token: str  # Google OAuth token for Gmail API

@dataclass
class UserSession:
    user_id: str
    email: str
    tokens: AuthTokens
    created_at: str
    expires_at: str

class AuthService:
    def __init__(self, cognito_client, user_pool_id: str, client_id: str):
        self.cognito = cognito_client
        self.user_pool_id = user_pool_id
        self.client_id = client_id
    
    async def initiate_google_oauth(self, redirect_uri: str) -> str:
        """Generate Google OAuth authorization URL"""
        pass
    
    async def handle_oauth_callback(self, code: str) -> UserSession:
        """Exchange OAuth code for tokens and create session"""
        pass
    
    async def refresh_session(self, refresh_token: str) -> AuthTokens:
        """Refresh expired access tokens"""
        pass
    
    async def validate_token(self, access_token: str) -> Optional[UserSession]:
        """Validate access token and return session if valid"""
        pass
    
    async def logout(self, user_id: str) -> bool:
        """Revoke tokens and clear session"""
        pass
```

### 2. Gmail Service

Interfaces with Google Gmail API to fetch and process emails.

```python
# gmail/service.py
from dataclasses import dataclass
from typing import List, Optional
from datetime import datetime

@dataclass
class EmailMetadata:
    message_id: str
    thread_id: str
    sender: str
    sender_name: str
    recipients: List[str]
    subject: str
    date: datetime
    labels: List[str]
    snippet: str
    has_attachments: bool

@dataclass
class Email:
    metadata: EmailMetadata
    body_plain: str
    body_html: Optional[str]
    attachments: List[dict]

class GmailService:
    def __init__(self, credentials_manager):
        self.credentials_manager = credentials_manager
    
    async def fetch_emails(
        self, 
        user_id: str, 
        since: Optional[datetime] = None,
        max_results: int = 100
    ) -> List[Email]:
        """Fetch emails from Gmail API with optional date filter"""
        pass
    
    async def get_email_by_id(self, user_id: str, message_id: str) -> Email:
        """Fetch a specific email by ID"""
        pass
    
    async def extract_plain_text(self, html_content: str) -> str:
        """Extract plain text from HTML email body"""
        pass
    
    async def store_emails(self, user_id: str, emails: List[Email]) -> bool:
        """Store fetched emails to DynamoDB"""
        pass
```

### 3. Email Agent

The core AI agent built with Strands framework for email analysis.

```python
# agent/email_agent.py
from strands import Agent, tool
from strands.models import BedrockModel
from bedrock_agentcore.runtime import BedrockAgentCoreApp
from bedrock_agentcore.memory import MemoryClient
from dataclasses import dataclass
from typing import List

@dataclass
class EmailSummary:
    email_id: str
    key_points: List[str]
    sender_context: str
    urgency_level: str  # "immediate", "today", "this_week", "no_rush"
    sentiment: str  # "positive", "neutral", "negative", "urgent"
    category: str  # "work", "personal", "promotional", "transactional"

@dataclass
class Recommendation:
    email_id: str
    action_type: str  # "reply", "forward", "archive", "follow_up", "delegate"
    suggestion: str
    priority: int  # 1-10
    deadline: Optional[str]

@dataclass
class ActionItem:
    email_id: str
    task: str
    deadline: Optional[str]
    assignee: Optional[str]
    status: str  # "pending", "in_progress", "completed"

@tool
def analyze_email(email_content: str, sender: str, subject: str) -> dict:
    """
    Analyze email content to extract key information.
    
    Args:
        email_content: The plain text content of the email
        sender: Email sender address
        subject: Email subject line
    
    Returns:
        dict containing analysis results
    """
    pass

@tool
def classify_priority(
    email_summary: dict, 
    sender_history: List[dict],
    user_preferences: dict
) -> str:
    """
    Classify email priority based on content and context.
    
    Args:
        email_summary: Summary of the email
        sender_history: Historical interactions with sender
        user_preferences: User's priority preferences
    
    Returns:
        Priority level: "critical", "high", "medium", "low"
    """
    pass

@tool
def generate_recommendation(
    email_summary: dict,
    action_items: List[dict],
    user_context: dict
) -> dict:
    """
    Generate actionable recommendation for an email.
    
    Args:
        email_summary: Summary of the email
        action_items: Extracted action items
        user_context: User's current context and preferences
    
    Returns:
        Recommendation with suggested action
    """
    pass

class EmailAgentService:
    def __init__(self, memory_id: str, region: str = "us-west-2"):
        self.memory_client = MemoryClient(region_name=region)
        self.memory_id = memory_id
        
        self.model = BedrockModel(
            model_id="amazon.nova-pro-v1:0",
            region_name=region
        )
        
        self.agent = Agent(
            model=self.model,
            tools=[analyze_email, classify_priority, generate_recommendation],
            system_prompt=self._get_system_prompt()
        )
    
    def _get_system_prompt(self) -> str:
        return """You are an intelligent email assistant that helps users manage their inbox efficiently.
        
Your responsibilities:
1. Analyze emails to extract key information and intent
2. Classify emails by priority based on content, sender, and urgency
3. Generate actionable recommendations for each email
4. Identify action items, deadlines, and follow-up requirements
5. Learn from user preferences to improve personalization

Always be concise, actionable, and prioritize the user's time."""
    
    async def process_email(self, email: Email, user_id: str) -> dict:
        """Process a single email and return analysis results"""
        pass
    
    async def generate_daily_digest(self, user_id: str, emails: List[Email]) -> dict:
        """Generate comprehensive daily digest"""
        pass
    
    async def chat(self, user_id: str, message: str, session_id: str) -> str:
        """Handle conversational interaction with the agent"""
        pass
```

### 4. Priority Classifier

Dedicated component for email priority classification with learning capabilities.

```python
# agent/priority_classifier.py
from dataclasses import dataclass
from typing import List, Dict
from enum import Enum

class PriorityLevel(Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"

@dataclass
class PriorityFactors:
    sender_importance: float  # 0-1
    subject_urgency: float    # 0-1
    content_urgency: float    # 0-1
    has_deadline: bool
    deadline_proximity: Optional[int]  # days until deadline
    historical_response_rate: float  # 0-1

class PriorityClassifier:
    def __init__(self, memory_client, memory_id: str):
        self.memory_client = memory_client
        self.memory_id = memory_id
        self.priority_weights = {
            "sender_importance": 0.25,
            "subject_urgency": 0.20,
            "content_urgency": 0.30,
            "deadline_factor": 0.25
        }
    
    async def classify(
        self, 
        email: Email, 
        user_id: str
    ) -> PriorityLevel:
        """Classify email priority"""
        pass
    
    async def learn_from_feedback(
        self, 
        email_id: str, 
        user_id: str,
        assigned_priority: PriorityLevel
    ) -> None:
        """Update classification model based on user feedback"""
        pass
    
    async def get_sender_importance(
        self, 
        sender: str, 
        user_id: str
    ) -> float:
        """Calculate sender importance from historical data"""
        pass
```

### 5. Backend API

FastAPI-based REST API serving the frontend.

```python
# api/main.py
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import HTTPBearer
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

app = FastAPI(title="Email Agent API", version="1.0.0")
security = HTTPBearer()

# Request/Response Models
class EmailListResponse(BaseModel):
    emails: List[dict]
    total: int
    page: int
    page_size: int
    has_more: bool

class EmailDetailResponse(BaseModel):
    email: dict
    summary: dict
    recommendations: List[dict]
    action_items: List[dict]
    priority: str

class DigestResponse(BaseModel):
    date: str
    total_emails: int
    by_priority: dict
    top_action_items: List[dict]
    key_recommendations: List[dict]
    summary: str

class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None

class ChatResponse(BaseModel):
    response: str
    session_id: str

# API Endpoints
@app.get("/api/emails", response_model=EmailListResponse)
async def list_emails(
    page: int = 1,
    page_size: int = 20,
    priority: Optional[str] = None,
    token: str = Depends(security)
):
    """List emails with pagination and optional priority filter"""
    pass

@app.get("/api/emails/{email_id}", response_model=EmailDetailResponse)
async def get_email(email_id: str, token: str = Depends(security)):
    """Get email details with AI analysis"""
    pass

@app.get("/api/digest", response_model=DigestResponse)
async def get_daily_digest(
    date: Optional[str] = None,
    token: str = Depends(security)
):
    """Get daily email digest"""
    pass

@app.post("/api/chat", response_model=ChatResponse)
async def chat_with_agent(
    request: ChatRequest,
    token: str = Depends(security)
):
    """Chat with the email agent"""
    pass

@app.post("/api/emails/{email_id}/priority")
async def update_priority(
    email_id: str,
    priority: str,
    token: str = Depends(security)
):
    """Update email priority (user feedback)"""
    pass

@app.post("/api/sync")
async def sync_emails(token: str = Depends(security)):
    """Trigger email sync from Gmail"""
    pass
```

### 6. AgentCore Runtime Integration

Wrapper for deploying the agent to AgentCore Runtime.

```python
# agent/runtime.py
from bedrock_agentcore.runtime import BedrockAgentCoreApp
from bedrock_agentcore.memory import MemoryClient
from strands import Agent
from strands.hooks import AgentInitializedEvent, MessageAddedEvent, HookProvider
import os

app = BedrockAgentCoreApp()
memory_client = MemoryClient(region_name='us-west-2')
MEMORY_ID = os.getenv('MEMORY_ID')

class EmailAgentMemoryHook(HookProvider):
    """Hook for managing agent memory persistence"""
    
    def on_agent_initialized(self, event):
        """Load conversation history on agent start"""
        if not MEMORY_ID:
            return
        
        session_id = event.agent.state.get("session_id", "default")
        turns = memory_client.get_last_k_turns(
            memory_id=MEMORY_ID,
            actor_id="user",
            session_id=session_id,
            k=5
        )
        
        if turns:
            context = "\n".join([
                f"{m['role']}: {m['content']['text']}"
                for t in turns for m in t
            ])
            event.agent.system_prompt += f"\n\nPrevious conversation:\n{context}"
    
    def on_message_added(self, event):
        """Save messages to memory"""
        if not MEMORY_ID:
            return
        
        msg = event.agent.messages[-1]
        memory_client.create_event(
            memory_id=MEMORY_ID,
            actor_id="user",
            session_id=event.agent.state.get("session_id", "default"),
            messages=[(str(msg["content"]), msg["role"])]
        )
    
    def register_hooks(self, registry):
        registry.add_callback(AgentInitializedEvent, self.on_agent_initialized)
        registry.add_callback(MessageAddedEvent, self.on_message_added)

# Initialize agent with memory hooks
agent = Agent(
    model="amazon.nova-pro-v1:0",
    system_prompt="You are an intelligent email assistant...",
    hooks=[EmailAgentMemoryHook()] if MEMORY_ID else [],
    state={"session_id": "default"}
)

@app.entrypoint
def invoke(payload, context):
    """Main entry point for AgentCore Runtime"""
    if hasattr(context, 'session_id'):
        agent.state.set("session_id", context.session_id)
    
    action = payload.get("action", "chat")
    
    if action == "chat":
        response = agent(payload.get("prompt", "Hello"))
        return {"response": response.message['content'][0]['text']}
    
    elif action == "analyze":
        # Process email analysis request
        pass
    
    elif action == "digest":
        # Generate daily digest
        pass
    
    return {"error": "Unknown action"}

if __name__ == "__main__":
    app.run()
```

## Data Models

### DynamoDB Table Design

#### Emails Table

**Table Name**: `email-agent-emails`

| Attribute | Type | Key | Description |
|-----------|------|-----|-------------|
| PK | String | Partition Key | `USER#{user_id}` |
| SK | String | Sort Key | `EMAIL#{date}#{message_id}` |
| GSI1PK | String | GSI1 Partition | `USER#{user_id}` |
| GSI1SK | String | GSI1 Sort | `PRIORITY#{priority}#{date}` |
| message_id | String | - | Gmail message ID |
| thread_id | String | - | Gmail thread ID |
| sender | String | - | Sender email address |
| sender_name | String | - | Sender display name |
| recipients | List | - | List of recipient emails |
| subject | String | - | Email subject |
| date | String | - | ISO8601 datetime |
| labels | List | - | Gmail labels |
| body_plain | String | - | Plain text body |
| body_html | String | - | HTML body (optional) |
| snippet | String | - | Email preview snippet |
| has_attachments | Boolean | - | Attachment flag |
| priority | String | - | Classified priority level |
| analysis | Map | - | AI analysis results |
| created_at | String | - | Record creation timestamp |
| updated_at | String | - | Last update timestamp |
| ttl | Number | - | TTL for auto-expiration (optional) |

**Access Patterns**:
1. Get emails by user and date range: `PK = USER#{user_id}, SK begins_with EMAIL#{date}`
2. Get emails by user and priority: `GSI1PK = USER#{user_id}, GSI1SK begins_with PRIORITY#{priority}`
3. Get single email: `PK = USER#{user_id}, SK = EMAIL#{date}#{message_id}`

#### User Preferences Table

**Table Name**: `email-agent-preferences`

| Attribute | Type | Key | Description |
|-----------|------|-----|-------------|
| PK | String | Partition Key | `USER#{user_id}` |
| SK | String | Sort Key | `PREF#{preference_type}` |
| important_senders | List | - | List of important sender emails |
| priority_keywords | List | - | Keywords indicating high priority |
| sender_weights | Map | - | Learned sender importance weights |
| response_preferences | Map | - | User response time preferences |
| created_at | String | - | Record creation timestamp |
| updated_at | String | - | Last update timestamp |

#### Digests Table

**Table Name**: `email-agent-digests`

| Attribute | Type | Key | Description |
|-----------|------|-----|-------------|
| PK | String | Partition Key | `USER#{user_id}` |
| SK | String | Sort Key | `DIGEST#{date}` |
| total_emails | Number | - | Total emails in digest |
| by_priority | Map | - | Count by priority level |
| top_action_items | List | - | Top action items |
| key_recommendations | List | - | Key recommendations |
| summary | String | - | AI-generated summary |
| created_at | String | - | Digest creation timestamp |

### DynamoDB Service

```python
# storage/dynamodb_service.py
import boto3
from boto3.dynamodb.conditions import Key, Attr
from typing import List, Optional, Dict
from datetime import datetime
from dataclasses import dataclass

@dataclass
class DynamoDBConfig:
    emails_table: str = "email-agent-emails"
    preferences_table: str = "email-agent-preferences"
    digests_table: str = "email-agent-digests"
    region: str = "us-west-2"

class EmailStorageService:
    def __init__(self, config: DynamoDBConfig):
        self.dynamodb = boto3.resource('dynamodb', region_name=config.region)
        self.emails_table = self.dynamodb.Table(config.emails_table)
        self.preferences_table = self.dynamodb.Table(config.preferences_table)
        self.digests_table = self.dynamodb.Table(config.digests_table)
    
    async def store_email(self, user_id: str, email: Email, analysis: dict) -> bool:
        """Store email with analysis to DynamoDB"""
        date_str = email.metadata.date.strftime("%Y-%m-%d")
        item = {
            "PK": f"USER#{user_id}",
            "SK": f"EMAIL#{date_str}#{email.metadata.message_id}",
            "GSI1PK": f"USER#{user_id}",
            "GSI1SK": f"PRIORITY#{analysis.get('priority', 'medium')}#{date_str}",
            "message_id": email.metadata.message_id,
            "thread_id": email.metadata.thread_id,
            "sender": email.metadata.sender,
            "sender_name": email.metadata.sender_name,
            "subject": email.metadata.subject,
            "date": email.metadata.date.isoformat(),
            "labels": email.metadata.labels,
            "body_plain": email.body_plain,
            "snippet": email.metadata.snippet,
            "has_attachments": email.metadata.has_attachments,
            "priority": analysis.get("priority", "medium"),
            "analysis": analysis,
            "created_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat()
        }
        self.emails_table.put_item(Item=item)
        return True
    
    async def get_emails_by_date_range(
        self, 
        user_id: str, 
        start_date: str, 
        end_date: str,
        limit: int = 100
    ) -> List[dict]:
        """Query emails within date range"""
        response = self.emails_table.query(
            KeyConditionExpression=Key('PK').eq(f"USER#{user_id}") & 
                                   Key('SK').between(f"EMAIL#{start_date}", f"EMAIL#{end_date}~"),
            Limit=limit
        )
        return response.get('Items', [])
    
    async def get_emails_by_priority(
        self, 
        user_id: str, 
        priority: str,
        limit: int = 50
    ) -> List[dict]:
        """Query emails by priority using GSI"""
        response = self.emails_table.query(
            IndexName='GSI1',
            KeyConditionExpression=Key('GSI1PK').eq(f"USER#{user_id}") & 
                                   Key('GSI1SK').begins_with(f"PRIORITY#{priority}"),
            Limit=limit
        )
        return response.get('Items', [])
    
    async def get_email_by_id(self, user_id: str, date: str, message_id: str) -> Optional[dict]:
        """Get single email by ID"""
        response = self.emails_table.get_item(
            Key={
                "PK": f"USER#{user_id}",
                "SK": f"EMAIL#{date}#{message_id}"
            }
        )
        return response.get('Item')
    
    async def update_email_priority(
        self, 
        user_id: str, 
        date: str, 
        message_id: str, 
        new_priority: str
    ) -> bool:
        """Update email priority (user feedback)"""
        self.emails_table.update_item(
            Key={
                "PK": f"USER#{user_id}",
                "SK": f"EMAIL#{date}#{message_id}"
            },
            UpdateExpression="SET priority = :p, GSI1SK = :gsi, updated_at = :u",
            ExpressionAttributeValues={
                ":p": new_priority,
                ":gsi": f"PRIORITY#{new_priority}#{date}",
                ":u": datetime.utcnow().isoformat()
            }
        )
        return True
    
    async def store_user_preferences(self, user_id: str, preferences: dict) -> bool:
        """Store or update user preferences"""
        item = {
            "PK": f"USER#{user_id}",
            "SK": "PREF#general",
            **preferences,
            "updated_at": datetime.utcnow().isoformat()
        }
        self.preferences_table.put_item(Item=item)
        return True
    
    async def get_user_preferences(self, user_id: str) -> Optional[dict]:
        """Get user preferences"""
        response = self.preferences_table.get_item(
            Key={
                "PK": f"USER#{user_id}",
                "SK": "PREF#general"
            }
        )
        return response.get('Item')
    
    async def store_digest(self, user_id: str, date: str, digest: dict) -> bool:
        """Store daily digest"""
        item = {
            "PK": f"USER#{user_id}",
            "SK": f"DIGEST#{date}",
            **digest,
            "created_at": datetime.utcnow().isoformat()
        }
        self.digests_table.put_item(Item=item)
        return True
    
    async def get_digest(self, user_id: str, date: str) -> Optional[dict]:
        """Get digest for specific date"""
        response = self.digests_table.get_item(
            Key={
                "PK": f"USER#{user_id}",
                "SK": f"DIGEST#{date}"
            }
        )
        return response.get('Item')
```

### Email JSON Schema (DynamoDB Item)

```json
{
  "PK": "USER#user123",
  "SK": "EMAIL#2024-01-15#msg_abc123",
  "GSI1PK": "USER#user123",
  "GSI1SK": "PRIORITY#high#2024-01-15",
  "message_id": "msg_abc123",
  "thread_id": "thread_xyz",
  "sender": "john@example.com",
  "sender_name": "John Doe",
  "recipients": ["user@example.com"],
  "subject": "Project Update Required",
  "date": "2024-01-15T10:30:00Z",
  "labels": ["INBOX", "IMPORTANT"],
  "body_plain": "Hi, please review the attached document...",
  "snippet": "Hi, please review the attached...",
  "has_attachments": true,
  "priority": "high",
  "analysis": {
    "summary": {
      "key_points": ["Review document", "Deadline Friday"],
      "sender_context": "Project manager",
      "urgency_level": "today",
      "sentiment": "neutral",
      "category": "work"
    },
    "recommendations": [{
      "action_type": "reply",
      "suggestion": "Acknowledge receipt and confirm review timeline",
      "priority": 8,
      "deadline": "2024-01-16"
    }],
    "action_items": [{
      "task": "Review attached document",
      "deadline": "2024-01-19",
      "assignee": null,
      "status": "pending"
    }]
  },
  "created_at": "2024-01-15T10:35:00Z",
  "updated_at": "2024-01-15T10:35:00Z"
}
```



## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

Based on the acceptance criteria analysis, the following correctness properties must be validated through property-based testing:

### Property 1: OAuth Scope Validation

*For any* OAuth authorization URL generated by the Auth_Service, the URL SHALL contain the Gmail read-only scope (`https://www.googleapis.com/auth/gmail.readonly`).

**Validates: Requirements 1.2**

### Property 2: Auth Token Lifecycle

*For any* valid OAuth callback code, exchanging it for tokens SHALL produce a valid UserSession, AND refreshing an unexpired refresh token SHALL produce new valid access tokens, AND logging out SHALL invalidate all associated tokens.

**Validates: Requirements 1.3, 1.4, 1.5, 1.6**

### Property 3: Email Metadata Completeness

*For any* email fetched from Gmail API, the resulting Email object SHALL contain non-null values for: message_id, sender, subject, date, and body_plain.

**Validates: Requirements 2.2**

### Property 4: Email Fetch Filtering

*For any* email fetch operation with a `since` timestamp, all returned emails SHALL have a date greater than or equal to the provided timestamp.

**Validates: Requirements 2.3**

### Property 5: Retry Behavior

*For any* Gmail API error that is retryable, the Gmail_Service SHALL attempt up to 3 retries with exponentially increasing delays (e.g., 1s, 2s, 4s).

**Validates: Requirements 2.4**

### Property 6: HTML to Plain Text Extraction

*For any* HTML email body, extracting plain text SHALL preserve all visible text content, AND the output SHALL not contain HTML tags.

**Validates: Requirements 2.6**

### Property 7: Email Analysis Completeness

*For any* valid email processed by the Email_Agent, the analysis result SHALL contain: an EmailSummary with key_points (non-empty list), urgency_level (valid enum value), and sentiment (valid enum value), AND at least one Recommendation with action_type and suggestion.

**Validates: Requirements 3.1, 3.2, 3.3, 3.4**

### Property 8: Preference-Aware Recommendations

*For any* two users with different stored preferences processing the same email, the generated recommendations SHALL differ based on their respective preferences.

**Validates: Requirements 3.6**

### Property 9: Priority Classification Validity

*For any* email classified by the Priority_Classifier, the assigned priority SHALL be exactly one of: "critical", "high", "medium", "low".

**Validates: Requirements 4.1**

### Property 10: Priority Factor Influence

*For any* email, adding a deadline within 24 hours SHALL result in equal or higher priority compared to the same email without a deadline.

**Validates: Requirements 4.2, 4.5**

### Property 11: Priority Learning

*For any* user feedback on email priority, subsequent classifications of similar emails (same sender, similar subject) SHALL trend toward the user-assigned priority over time.

**Validates: Requirements 4.3**

### Property 12: Email Sorting by Priority

*For any* list of emails returned by the API with priority sorting enabled, emails SHALL be ordered such that Critical > High > Medium > Low.

**Validates: Requirements 4.4**

### Property 13: Memory Round-Trip

*For any* conversation message stored in Memory_Service, retrieving the last K turns SHALL include that message if K is sufficient, AND stored user preferences SHALL be retrievable in subsequent sessions.

**Validates: Requirements 5.1, 5.2, 5.3, 5.4**

### Property 14: Digest Completeness

*For any* daily digest generated from a set of emails, the digest SHALL contain: total email count matching input, breakdown by priority level summing to total, and at least one recommendation if any emails exist.

**Validates: Requirements 6.1, 6.2**

### Property 15: API Authentication Enforcement

*For any* API request without a valid authentication token, the Backend_API SHALL return HTTP 401 Unauthorized status.

**Validates: Requirements 7.2**

### Property 16: API Pagination Bounds

*For any* paginated API response with page_size N, the number of returned items SHALL be less than or equal to N.

**Validates: Requirements 7.3**

### Property 17: API Error Response Format

*For any* error condition in the Backend_API, the response SHALL contain an appropriate HTTP status code (4xx for client errors, 5xx for server errors) and a JSON body with an "error" field containing a descriptive message.

**Validates: Requirements 7.4**

### Property 18: API Serialization Round-Trip

*For any* valid EmailSummary object, serializing to JSON and deserializing back SHALL produce an equivalent object.

**Validates: Requirements 7.5, 7.6**

### Property 19: Chat Interaction Completeness

*For any* chat message sent to the Email_Agent, a non-empty response SHALL be returned within the timeout period.

**Validates: Requirements 8.3**

### Property 20: DynamoDB Storage Round-Trip

*For any* email stored to DynamoDB, the item SHALL have correct partition key (`USER#{user_id}`) and sort key (`EMAIL#{date}#{message_id}`), AND querying by user_id and date range SHALL return the stored email with all fields intact.

**Validates: Requirements 2.5, 10.1, 10.2, 10.3**

## Error Handling

### Authentication Errors

| Error Condition | Handling Strategy | User Impact |
|----------------|-------------------|-------------|
| Invalid OAuth code | Return 400 with error message | Redirect to login |
| Expired access token | Auto-refresh using refresh token | Transparent to user |
| Invalid refresh token | Clear session, redirect to login | Re-authentication required |
| Cognito service unavailable | Retry with backoff, then fail gracefully | Temporary service unavailable message |

### Gmail API Errors

| Error Condition | Handling Strategy | User Impact |
|----------------|-------------------|-------------|
| Rate limit exceeded (429) | Exponential backoff, max 3 retries | Delayed email sync |
| Invalid credentials (401) | Trigger re-authentication flow | Re-link Gmail account |
| Quota exceeded | Log error, notify user | Manual sync required later |
| Network timeout | Retry with backoff | Brief delay in loading |

### Agent Processing Errors

| Error Condition | Handling Strategy | User Impact |
|----------------|-------------------|-------------|
| Model invocation failure | Retry once, then return partial results | Some analysis may be missing |
| Memory service unavailable | Continue without personalization | Generic recommendations |
| Malformed email content | Skip problematic email, log error | Email shown without analysis |
| Token limit exceeded | Truncate email content, retry | Partial analysis |

### Storage Errors (DynamoDB)

| Error Condition | Handling Strategy | User Impact |
|----------------|-------------------|-------------|
| DynamoDB write failure | Retry with backoff, queue for later | Delayed persistence |
| DynamoDB read failure | Return cached data if available | Stale data shown |
| Throughput exceeded | Exponential backoff, auto-scaling | Brief delay |
| Item size exceeded | Truncate large fields, log warning | Partial data stored |

## Testing Strategy

### Dual Testing Approach

This project requires both unit tests and property-based tests for comprehensive coverage:

- **Unit tests**: Verify specific examples, edge cases, integration points, and error conditions
- **Property tests**: Verify universal properties across all valid inputs using randomized testing

### Property-Based Testing Configuration

**Framework**: Hypothesis (Python)

```python
# Install: pip install hypothesis
from hypothesis import given, strategies as st, settings

# Configuration for all property tests
@settings(max_examples=100, deadline=None)
```

**Test Annotation Format**:
```python
# Feature: personalized-email-agent, Property N: [Property Title]
# Validates: Requirements X.Y
```

### Test Categories

#### 1. Authentication Tests
- Unit tests for OAuth URL generation
- Property tests for token lifecycle (Property 2)
- Integration tests for Cognito interaction

#### 2. Gmail Service Tests
- Unit tests for email parsing edge cases
- Property tests for metadata completeness (Property 3)
- Property tests for date filtering (Property 4)
- Property tests for HTML extraction (Property 6)

#### 3. Agent Tests
- Property tests for analysis completeness (Property 7)
- Property tests for preference influence (Property 8)
- Integration tests with mock Bedrock responses

#### 4. Priority Classifier Tests
- Property tests for classification validity (Property 9)
- Property tests for factor influence (Property 10)
- Property tests for learning behavior (Property 11)

#### 5. API Tests
- Property tests for authentication enforcement (Property 15)
- Property tests for pagination bounds (Property 16)
- Property tests for error response format (Property 17)
- Property tests for serialization round-trip (Property 18)

#### 6. Storage Tests (DynamoDB)
- Property tests for storage round-trip (Property 20)
- Unit tests for partition/sort key generation
- Integration tests for GSI queries
- Unit tests for query access patterns

### Test Data Generators

```python
from hypothesis import strategies as st
from datetime import datetime, timedelta

# Email generator
email_strategy = st.fixed_dictionaries({
    "message_id": st.text(min_size=10, max_size=50),
    "sender": st.emails(),
    "subject": st.text(min_size=1, max_size=200),
    "date": st.datetimes(min_value=datetime(2020, 1, 1)),
    "body_plain": st.text(min_size=10, max_size=5000),
    "labels": st.lists(st.sampled_from(["INBOX", "IMPORTANT", "STARRED", "UNREAD"])),
})

# Priority level generator
priority_strategy = st.sampled_from(["critical", "high", "medium", "low"])

# User preferences generator
preferences_strategy = st.fixed_dictionaries({
    "important_senders": st.lists(st.emails(), max_size=10),
    "priority_keywords": st.lists(st.text(min_size=3, max_size=20), max_size=20),
    "response_time_preference": st.sampled_from(["immediate", "same_day", "next_day"]),
})
```

### Continuous Integration

Tests should run on every commit with the following stages:
1. **Fast tests**: Unit tests and quick property tests (max_examples=10)
2. **Full tests**: Complete property test suite (max_examples=100)
3. **Integration tests**: End-to-end tests with mocked external services

