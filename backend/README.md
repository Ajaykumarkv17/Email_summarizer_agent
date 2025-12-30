# Email Agent Backend

Personalized Email Agent Assistant Backend built with FastAPI.

## Setup

1. Create a virtual environment:
```bash
python -m venv .venv
```

2. Activate the virtual environment:
- Windows: `.venv\Scripts\activate`
- Unix/macOS: `source .venv/bin/activate`

3. Install dependencies:
```bash
pip install -e ".[dev]"
```

## Running the Server

```bash
uvicorn app.main:app --reload
```

## Running Tests

```bash
pytest
```

## Project Structure

```
backend/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI application entry point
│   ├── api/                  # API routes
│   ├── auth/                 # Authentication service
│   ├── gmail/                # Gmail integration service
│   ├── agent/                # Email agent and tools
│   ├── storage/              # DynamoDB storage service
│   └── models/               # Pydantic data models
├── tests/                    # Test files
├── pyproject.toml
└── README.md
```
