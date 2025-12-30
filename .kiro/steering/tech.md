# Tech Stack

## Backend (Python)

- **Framework**: FastAPI
- **Runtime**: Python 3.11+
- **Build System**: Hatchling (pyproject.toml)
- **AI/Agent**: Strands Agents framework with Amazon Bedrock Nova Pro model
- **Deployment**: Amazon Bedrock AgentCore Runtime
- **Memory**: AgentCore Memory for conversation and semantic memory

### Key Dependencies

- `fastapi`, `uvicorn` - Web framework and ASGI server
- `strands-agents`, `strands-agents-tools` - Agent framework
- `bedrock-agentcore` - AgentCore integration
- `boto3` - AWS SDK
- `pydantic`, `pydantic-settings` - Data validation and settings
- `google-auth`, `google-api-python-client` - Gmail API integration
- `beautifulsoup4` - HTML parsing

### Dev Tools

- `pytest`, `pytest-asyncio` - Testing
- `hypothesis` - Property-based testing
- `ruff` - Linting (line-length: 100)
- `mypy` - Type checking (strict mode)

## Frontend (TypeScript)

- **Framework**: Next.js 14 (App Router)
- **UI**: React 18, Tailwind CSS
- **Language**: TypeScript 5.3+

## Infrastructure (AWS)

- **Database**: Amazon DynamoDB (3 tables: emails, preferences, digests)
- **Auth**: Amazon Cognito + Google OAuth
- **IaC**: AWS CloudFormation
- **AI**: Amazon Bedrock (Nova Pro model)

## Common Commands

### Backend

```bash
# Setup
cd backend
python -m venv .venv
.venv\Scripts\activate  # Windows
pip install -e ".[dev]"

# Run server
uvicorn app.main:app --reload

# Run tests
pytest

# Lint
ruff check .

# Type check
mypy .
```

### Frontend

```bash
# Setup
cd frontend
npm install

# Run dev server
npm run dev

# Build
npm run build

# Lint
npm run lint
```

### Infrastructure

```bash
# Deploy DynamoDB tables
aws cloudformation deploy \
  --template-file infrastructure/cloudformation/dynamodb-tables.yaml \
  --stack-name email-agent-dynamodb-dev \
  --parameter-overrides Environment=dev
```
