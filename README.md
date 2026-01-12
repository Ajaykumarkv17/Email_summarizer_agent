# Personalized Email Agent Assistant

An AI-powered email management application that connects to your Gmail inbox, analyzes emails using Amazon Bedrock's Nova Pro model, and provides intelligent recommendations and priority classification.

## Features

- 🔐 **Secure Authentication** - Google OAuth 2.0 + Amazon Cognito
- 📧 **Gmail Integration** - Read-only access to your inbox
- 🤖 **AI-Powered Analysis** - Email summarization, sentiment analysis, and action item extraction
- ⚡ **Smart Priority Classification** - Automatic categorization (Critical, High, Medium, Low)
- 📊 **Daily Digests** - Comprehensive summaries of your important emails
- 💬 **Chat Interface** - Conversational interaction with the AI agent
- 🧠 **Personalization** - Learns from your preferences over time

## Tech Stack

| Component | Technology |
|-----------|------------|
| Backend | Python 3.11+, FastAPI |
| Frontend | Next.js 14, React, TypeScript, Tailwind CSS |
| AI/ML | Amazon Bedrock (Nova Pro), Strands Agents |
| Database | Amazon DynamoDB |
| Auth | Amazon Cognito, Google OAuth 2.0 |
| Infrastructure | AWS CloudFormation |

## Quick Start

👉 **See [QUICKSTART.md](./QUICKSTART.md) for complete setup instructions.**

### Prerequisites

- Python 3.11+
- Node.js 18+
- AWS Account with Bedrock access
- Google Cloud Platform account

### TL;DR Setup

```bash
# 1. Clone the repository
git clone <repository-url>
cd email-agent-assistant

# 2. Set up backend
cd backend
python -m venv .venv
.venv\Scripts\activate  # Windows
pip install -e ".[dev]"
cp .env.example .env
# Edit .env with your credentials

# 3. Set up frontend
cd ../frontend
npm install
cp .env.local.example .env.local
# Edit .env.local with your credentials

# 4. Run the application
# Terminal 1: Backend
cd backend && uvicorn app.main:app --reload

# Terminal 2: Frontend
cd frontend && npm run dev
```

Or use the startup scripts:
- **Windows**: `start-dev.bat`
- **macOS/Linux**: `./start-dev.sh`

## Project Structure

```
├── backend/                 # Python FastAPI backend
│   ├── app/
│   │   ├── api/            # REST API routes
│   │   ├── auth/           # Authentication service
│   │   ├── gmail/          # Gmail API integration
│   │   ├── agent/          # AI agent and tools
│   │   ├── storage/        # DynamoDB service
│   │   └── models/         # Pydantic models
│   └── tests/              # Property-based tests
│
├── frontend/               # Next.js frontend
│   └── src/
│       ├── app/           # App Router pages
│       ├── components/    # React components
│       └── lib/           # Utilities and API client
│
├── infrastructure/         # AWS CloudFormation templates
│   └── cloudformation/
│
└── .kiro/specs/           # Feature specifications
```

## Documentation

- [QUICKSTART.md](./QUICKSTART.md) - Complete setup guide with all prerequisites
- [backend/README.md](./backend/README.md) - Backend development guide
- [backend/DEPLOYMENT.md](./backend/DEPLOYMENT.md) - AgentCore deployment guide
- [infrastructure/README.md](./infrastructure/README.md) - AWS infrastructure details

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/auth/google/url` | GET | Get Google OAuth URL |
| `/api/auth/callback` | GET | OAuth callback handler |
| `/api/emails` | GET | List emails with pagination |
| `/api/emails/{id}` | GET | Get email details with AI analysis |
| `/api/digest` | GET | Get daily email digest |
| `/api/chat` | POST | Chat with the AI agent |
| `/api/sync` | POST | Sync emails from Gmail |

## Running Tests

```bash
# Backend tests (142 property-based tests)
cd backend
pytest tests/ -v

# Frontend build verification
cd frontend
npm run build
```

## Architecture

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   Next.js   │────▶│   FastAPI   │────▶│   Bedrock   │
│   :3000     │     │   :8000     │     │  Nova Pro   │
└─────────────┘     └─────────────┘     └─────────────┘
       │                   │
       │                   ▼
       │            ┌─────────────┐
       │            │  DynamoDB   │
       │            └─────────────┘
       ▼                   │
┌─────────────┐     ┌─────────────┐
│   Google    │     │   Cognito   │
│   OAuth     │     │             │
└─────────────┘     └─────────────┘
```

## License

MIT

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run tests: `pytest tests/ -v`
5. Submit a pull request
