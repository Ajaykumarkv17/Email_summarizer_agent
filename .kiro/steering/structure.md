# Project Structure

```
├── backend/                    # Python FastAPI backend
│   ├── app/
│   │   ├── main.py            # FastAPI entry point
│   │   ├── config.py          # Settings via pydantic-settings
│   │   ├── api/               # REST API routes
│   │   ├── auth/              # Authentication (Cognito + Google OAuth)
│   │   ├── gmail/             # Gmail API integration
│   │   ├── agent/             # Email agent, tools, priority classifier
│   │   ├── storage/           # DynamoDB service layer
│   │   └── models/            # Pydantic data models
│   ├── tests/                 # pytest tests
│   └── pyproject.toml         # Python dependencies and tool config
│
├── frontend/                   # Next.js frontend
│   ├── src/
│   │   └── app/               # App Router pages and layouts
│   ├── package.json
│   ├── tailwind.config.ts
│   └── tsconfig.json
│
├── infrastructure/             # AWS infrastructure
│   └── cloudformation/
│       └── dynamodb-tables.yaml
│
└── .kiro/
    ├── specs/                 # Feature specifications
    └── steering/              # AI assistant guidance
```

## Key Patterns

### Backend Organization

- **Service Layer**: Each domain (auth, gmail, agent, storage) has its own module
- **Config**: Environment variables loaded via `pydantic-settings` in `config.py`
- **Models**: Pydantic models for request/response validation and data structures
- **Agent Tools**: Decorated with `@tool` from strands framework

### DynamoDB Key Design

- **Partition Key (PK)**: `USER#{user_id}` for user-scoped data
- **Sort Key (SK)**: Composite keys like `EMAIL#{date}#{message_id}`
- **GSI1**: Priority-based queries with `PRIORITY#{level}#{date}`

### Frontend Organization

- **App Router**: Pages in `src/app/` directory
- **Styling**: Tailwind CSS with custom primary color palette
