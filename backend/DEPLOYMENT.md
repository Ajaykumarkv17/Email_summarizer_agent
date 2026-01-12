# AgentCore Runtime Deployment Guide

This guide explains how to deploy the Email Agent to Amazon Bedrock AgentCore Runtime.

## Prerequisites

1. **AWS CLI** configured with appropriate credentials
2. **Python 3.11+** installed
3. **AgentCore CLI** installed:
   ```bash
   pip install bedrock-agentcore-starter-toolkit
   ```

## Environment Variables

The following environment variables are used by the deployed agent:

| Variable | Description | Default |
|----------|-------------|---------|
| `AGENTCORE_MEMORY_ID` | AgentCore Memory resource ID for conversation persistence | (empty - memory disabled) |
| `AWS_REGION` | AWS region for Bedrock and other services | `us-west-2` |
| `BEDROCK_MODEL_ID` | Bedrock model ID for the agent | `amazon.nova-pro-v1:0` |

## Deployment Steps

### 1. Configure the Agent

From the `backend/` directory:

```bash
cd backend
agentcore configure --entrypoint app/agent/runtime.py --non-interactive
```

Or with custom options:

```bash
agentcore configure \
  --entrypoint app/agent/runtime.py \
  --name email-agent \
  --runtime PYTHON_3_11 \
  --requirements-file requirements.txt \
  --region us-west-2 \
  --non-interactive
```

### 2. Deploy to AWS

```bash
agentcore launch
```

With environment variables:

```bash
agentcore launch \
  --env AGENTCORE_MEMORY_ID=your-memory-id \
  --env AWS_REGION=us-west-2 \
  --env BEDROCK_MODEL_ID=amazon.nova-pro-v1:0
```

### 3. Test the Deployed Agent

Test chat action:
```bash
agentcore invoke '{"action": "chat", "prompt": "Hello! What can you help me with?"}'
```

Test analyze action:
```bash
agentcore invoke '{
  "action": "analyze",
  "email_id": "test-123",
  "sender": "john@example.com",
  "subject": "Project Update Required",
  "body": "Please review the attached document by Friday."
}'
```

Test digest action:
```bash
agentcore invoke '{
  "action": "digest",
  "date": "2025-01-11",
  "emails": [
    {
      "id": "email-1",
      "sender": "boss@company.com",
      "subject": "Urgent: Q1 Report",
      "body": "Please submit the Q1 report by EOD.",
      "received_at": "2025-01-11T09:00:00Z"
    }
  ]
}'
```

### 4. Check Status

```bash
agentcore status
```

### 5. View Logs

Logs are available in Amazon CloudWatch under the AgentCore log group.

### 6. Clean Up

To destroy the deployed agent:

```bash
agentcore destroy --force
```

## Supported Actions

The agent supports three actions:

### Chat Action
Conversational interaction with the email agent.

**Payload:**
```json
{
  "action": "chat",
  "prompt": "Your message here",
  "user_id": "optional-user-id",
  "session_id": "optional-session-id"
}
```

### Analyze Action
Analyze a single email for priority, recommendations, and action items.

**Payload:**
```json
{
  "action": "analyze",
  "email_id": "unique-email-id",
  "sender": "sender@example.com",
  "subject": "Email subject",
  "body": "Email body content",
  "received_at": "2025-01-11T10:00:00Z",
  "user_preferences": {}
}
```

### Digest Action
Generate a daily email digest from a list of emails.

**Payload:**
```json
{
  "action": "digest",
  "date": "2025-01-11",
  "emails": [
    {
      "id": "email-id",
      "sender": "sender@example.com",
      "subject": "Subject",
      "body": "Body",
      "received_at": "2025-01-11T10:00:00Z"
    }
  ],
  "user_preferences": {}
}
```

## Memory Configuration

To enable conversation memory:

1. Create an AgentCore Memory resource in AWS
2. Set the `AGENTCORE_MEMORY_ID` environment variable during deployment
3. The agent will automatically persist conversation history

## Troubleshooting

### Common Issues

1. **Missing dependencies**: Ensure `requirements.txt` includes all necessary packages
2. **Import errors**: Verify the entrypoint path is correct (`app/agent/runtime.py`)
3. **Memory not working**: Check that `AGENTCORE_MEMORY_ID` is set correctly

### Logs

Check CloudWatch logs for detailed error messages:
```bash
aws logs tail /aws/agentcore/email-agent --follow
```
