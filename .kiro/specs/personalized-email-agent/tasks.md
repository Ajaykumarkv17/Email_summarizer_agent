# Implementation Plan: Personalized Email Agent Assistant

## Overview

This implementation plan breaks down the development of the Personalized Email Agent Assistant into incremental, testable tasks. The plan follows a bottom-up approach: starting with core infrastructure and data models, then building services, and finally integrating the frontend.

## Tasks

- [x] 1. Project Setup and Infrastructure
  - [x] 1.1 Initialize Python backend project with FastAPI
    - Create project structure with `backend/` directory
    - Set up `pyproject.toml` with dependencies: fastapi, uvicorn, boto3, strands-agents, bedrock-agentcore, pydantic, hypothesis
    - Create virtual environment and install dependencies
    - _Requirements: 7.1_

  - [x] 1.2 Initialize Next.js frontend project
    - Create `frontend/` directory with Next.js 14+ app router
    - Configure TypeScript, Tailwind CSS for styling
    - Set up environment variables structure
    - _Requirements: 8.1_

  - [x] 1.3 Create DynamoDB table definitions
    - Create CloudFormation/CDK template for emails table with GSI
    - Create preferences table definition
    - Create digests table definition
    - Include encryption at rest configuration
    - _Requirements: 10.1, 10.2_

- [ ] 2. Data Models and Storage Layer
  - [ ] 2.1 Implement core data models
    - Create Pydantic models: Email, EmailMetadata, EmailSummary, Recommendation, ActionItem
    - Create PriorityLevel enum
    - Create AuthTokens and UserSession models
    - _Requirements: 2.2, 3.2, 7.5_

  - [ ] 2.2 Write property test for API serialization round-trip
    - **Property 18: API Serialization Round-Trip**
    - **Validates: Requirements 7.5, 7.6**

  - [ ] 2.3 Implement DynamoDB storage service
    - Create EmailStorageService class with boto3
    - Implement store_email, get_emails_by_date_range, get_emails_by_priority methods
    - Implement get_email_by_id, update_email_priority methods
    - Implement user preferences and digest storage methods
    - _Requirements: 2.5, 10.1, 10.2, 10.3_

  - [ ] 2.4 Write property test for DynamoDB storage round-trip
    - **Property 20: DynamoDB Storage Round-Trip**
    - **Validates: Requirements 2.5, 10.1, 10.2, 10.3**

- [ ] 3. Authentication Service
  - [ ] 3.1 Implement Google OAuth integration
    - Create AuthService class with OAuth URL generation
    - Implement OAuth callback handler for token exchange
    - Configure Gmail read-only scope
    - _Requirements: 1.1, 1.2_

  - [ ] 3.2 Write property test for OAuth scope validation
    - **Property 1: OAuth Scope Validation**
    - **Validates: Requirements 1.2**

  - [ ] 3.3 Implement Cognito session management
    - Integrate with Amazon Cognito for user sessions
    - Implement token refresh logic
    - Implement logout with token revocation
    - _Requirements: 1.3, 1.4, 1.5, 1.6_

  - [ ] 3.4 Write property test for auth token lifecycle
    - **Property 2: Auth Token Lifecycle**
    - **Validates: Requirements 1.3, 1.4, 1.5, 1.6**

- [ ] 4. Checkpoint - Core Infrastructure
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 5. Gmail Service
  - [ ] 5.1 Implement Gmail API client
    - Create GmailService class with credentials management
    - Implement fetch_emails method with date filtering
    - Implement get_email_by_id method
    - _Requirements: 2.1, 2.2, 2.3_

  - [ ] 5.2 Write property test for email metadata completeness
    - **Property 3: Email Metadata Completeness**
    - **Validates: Requirements 2.2**

  - [ ] 5.3 Write property test for email fetch filtering
    - **Property 4: Email Fetch Filtering**
    - **Validates: Requirements 2.3**

  - [ ] 5.4 Implement retry logic for Gmail API
    - Add exponential backoff retry decorator
    - Configure max 3 retries with 1s, 2s, 4s delays
    - Handle rate limiting and transient errors
    - _Requirements: 2.4_

  - [ ] 5.5 Write property test for retry behavior
    - **Property 5: Retry Behavior**
    - **Validates: Requirements 2.4**

  - [ ] 5.6 Implement HTML to plain text extraction
    - Create extract_plain_text method using BeautifulSoup or similar
    - Preserve text structure while removing HTML tags
    - Handle edge cases: empty content, malformed HTML
    - _Requirements: 2.6_

  - [ ] 5.7 Write property test for HTML extraction
    - **Property 6: HTML to Plain Text Extraction**
    - **Validates: Requirements 2.6**

- [ ] 6. Checkpoint - Gmail Integration
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 7. Email Agent Core
  - [ ] 7.1 Implement Strands Agent with tools
    - Create EmailAgentService class with BedrockModel (Nova Pro)
    - Implement analyze_email tool
    - Implement classify_priority tool
    - Implement generate_recommendation tool
    - _Requirements: 3.1, 3.2, 3.3, 3.4, 3.5_

  - [ ] 7.2 Write property test for email analysis completeness
    - **Property 7: Email Analysis Completeness**
    - **Validates: Requirements 3.1, 3.2, 3.3, 3.4**

  - [ ] 7.3 Implement AgentCore Memory integration
    - Create EmailAgentMemoryHook class
    - Implement on_agent_initialized for loading conversation history
    - Implement on_message_added for saving messages
    - Configure short-term and long-term memory strategies
    - _Requirements: 5.1, 5.2, 5.3, 5.4, 5.5_

  - [ ] 7.4 Write property test for memory round-trip
    - **Property 13: Memory Round-Trip**
    - **Validates: Requirements 5.1, 5.2, 5.3, 5.4**

  - [ ] 7.5 Implement preference-aware recommendations
    - Load user preferences from Memory_Service
    - Incorporate preferences into recommendation generation
    - _Requirements: 3.6_

  - [ ] 7.6 Write property test for preference-aware recommendations
    - **Property 8: Preference-Aware Recommendations**
    - **Validates: Requirements 3.6**

- [ ] 8. Priority Classifier
  - [ ] 8.1 Implement PriorityClassifier class
    - Create classify method with factor-based scoring
    - Implement sender importance calculation
    - Implement deadline detection and urgency scoring
    - _Requirements: 4.1, 4.2, 4.5_

  - [ ] 8.2 Write property test for priority classification validity
    - **Property 9: Priority Classification Validity**
    - **Validates: Requirements 4.1**

  - [ ] 8.3 Write property test for priority factor influence
    - **Property 10: Priority Factor Influence**
    - **Validates: Requirements 4.2, 4.5**

  - [ ] 8.4 Implement priority learning from feedback
    - Create learn_from_feedback method
    - Update sender weights based on user corrections
    - Store learned weights in preferences
    - _Requirements: 4.3_

  - [ ] 8.5 Write property test for priority learning
    - **Property 11: Priority Learning**
    - **Validates: Requirements 4.3**

- [ ] 9. Checkpoint - Agent Core
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 10. Daily Digest Generation
  - [ ] 10.1 Implement digest generation
    - Create generate_daily_digest method in EmailAgentService
    - Aggregate emails by priority
    - Extract top action items and recommendations
    - Generate AI summary
    - _Requirements: 6.1, 6.2_

  - [ ] 10.2 Write property test for digest completeness
    - **Property 14: Digest Completeness**
    - **Validates: Requirements 6.1, 6.2**

- [ ] 11. Backend API Endpoints
  - [ ] 11.1 Implement authentication middleware
    - Create token validation dependency
    - Return 401 for invalid/missing tokens
    - Extract user_id from validated token
    - _Requirements: 7.2_

  - [ ] 11.2 Write property test for API authentication enforcement
    - **Property 15: API Authentication Enforcement**
    - **Validates: Requirements 7.2**

  - [ ] 11.3 Implement email list endpoint
    - Create GET /api/emails with pagination
    - Support priority filtering via query param
    - Sort by priority (Critical > High > Medium > Low)
    - _Requirements: 4.4, 7.3_

  - [ ] 11.4 Write property test for API pagination bounds
    - **Property 16: API Pagination Bounds**
    - **Validates: Requirements 7.3**

  - [ ] 11.5 Write property test for email sorting by priority
    - **Property 12: Email Sorting by Priority**
    - **Validates: Requirements 4.4**

  - [ ] 11.6 Implement email detail endpoint
    - Create GET /api/emails/{email_id}
    - Return email with summary, recommendations, action items
    - _Requirements: 8.2_

  - [ ] 11.7 Implement digest endpoint
    - Create GET /api/digest with optional date param
    - Return daily digest for specified or current date
    - _Requirements: 6.3_

  - [ ] 11.8 Implement chat endpoint
    - Create POST /api/chat
    - Forward messages to Email_Agent
    - Return agent response with session_id
    - _Requirements: 8.3_

  - [ ] 11.9 Write property test for chat interaction completeness
    - **Property 19: Chat Interaction Completeness**
    - **Validates: Requirements 8.3**

  - [ ] 11.10 Implement priority update endpoint
    - Create POST /api/emails/{email_id}/priority
    - Update priority in DynamoDB
    - Trigger learning from feedback
    - _Requirements: 4.3_

  - [ ] 11.11 Implement sync endpoint
    - Create POST /api/sync
    - Trigger Gmail fetch and analysis
    - _Requirements: 2.1_

  - [ ] 11.12 Implement error handling middleware
    - Create exception handlers for common errors
    - Return appropriate HTTP status codes
    - Include error field in JSON response
    - _Requirements: 7.4_

  - [ ] 11.13 Write property test for API error response format
    - **Property 17: API Error Response Format**
    - **Validates: Requirements 7.4**

- [ ] 12. Checkpoint - Backend API
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 13. AgentCore Runtime Deployment
  - [ ] 13.1 Create AgentCore Runtime wrapper
    - Create runtime.py with BedrockAgentCoreApp
    - Implement @app.entrypoint invoke function
    - Handle chat, analyze, and digest actions
    - _Requirements: 9.1, 9.2, 9.3_

  - [ ] 13.2 Create deployment configuration
    - Create requirements.txt for deployment
    - Configure agentcore CLI settings
    - Set up environment variables for MEMORY_ID
    - _Requirements: 9.1, 9.2_

- [ ] 14. Frontend Implementation
  - [ ] 14.1 Implement authentication flow
    - Create login page with Google OAuth button
    - Implement OAuth callback handling
    - Store tokens in secure cookies/session
    - _Requirements: 1.1, 8.1_

  - [ ] 14.2 Implement dashboard page
    - Create main dashboard layout
    - Display daily digest summary
    - Show priority-grouped email list
    - _Requirements: 8.1_

  - [ ] 14.3 Implement email detail view
    - Create email detail component
    - Display full email content
    - Show AI summary and recommendations
    - Display action items
    - _Requirements: 8.2_

  - [ ] 14.4 Implement chat interface
    - Create chat component with message history
    - Implement message sending to API
    - Display agent responses
    - _Requirements: 8.3_

  - [ ] 14.5 Implement loading states and error handling
    - Add loading indicators for API calls
    - Implement error boundaries
    - Display user-friendly error messages
    - _Requirements: 8.4_

  - [ ] 14.6 Implement responsive design
    - Ensure mobile-friendly layout
    - Test on various screen sizes
    - _Requirements: 8.5_

- [ ] 15. Final Checkpoint - Integration
  - Ensure all tests pass, ask the user if questions arise.
  - Verify end-to-end flow from authentication to email analysis

## Notes

- All property-based tests are required for comprehensive correctness validation
- Each task references specific requirements for traceability
- Checkpoints ensure incremental validation
- Property tests validate universal correctness properties using Hypothesis framework (100 iterations per test)
- Unit tests should be added alongside implementation for edge cases and error conditions
