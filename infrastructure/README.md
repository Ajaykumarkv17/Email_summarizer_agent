# Infrastructure

This directory contains infrastructure-as-code templates for the Email Agent Assistant.

## CloudFormation Templates

### DynamoDB Tables (`cloudformation/dynamodb-tables.yaml`)

Creates three DynamoDB tables with encryption at rest:

1. **Emails Table** (`email-agent-emails-{env}`)
   - Partition Key: `PK` (USER#{user_id})
   - Sort Key: `SK` (EMAIL#{date}#{message_id})
   - GSI1: For priority-based queries
     - GSI1PK: `USER#{user_id}`
     - GSI1SK: `PRIORITY#{priority}#{date}`

2. **Preferences Table** (`email-agent-preferences-{env}`)
   - Partition Key: `PK` (USER#{user_id})
   - Sort Key: `SK` (PREF#{preference_type})

3. **Digests Table** (`email-agent-digests-{env}`)
   - Partition Key: `PK` (USER#{user_id})
   - Sort Key: `SK` (DIGEST#{date})
   - TTL enabled for automatic cleanup

## Deployment

### Deploy DynamoDB Tables

```bash
aws cloudformation deploy \
  --template-file cloudformation/dynamodb-tables.yaml \
  --stack-name email-agent-dynamodb-dev \
  --parameter-overrides Environment=dev
```

### Delete Stack

```bash
aws cloudformation delete-stack --stack-name email-agent-dynamodb-dev
```

## Security Features

- All tables use AWS KMS encryption at rest (SSE)
- Point-in-time recovery enabled for data protection
- Pay-per-request billing mode for cost optimization
