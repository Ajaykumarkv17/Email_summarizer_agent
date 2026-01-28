# Personalized Email Agent Assistant - Quickstart Guide

A comprehensive guide to set up and run the Email Agent Assistant locally with all prerequisites.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Google OAuth Setup](#google-oauth-setup)
3. [AWS Infrastructure Setup](#aws-infrastructure-setup)
4. [Backend Setup](#backend-setup)
5. [Frontend Setup](#frontend-setup)
6. [Running the Application](#running-the-application)
7. [Testing the Application](#testing-the-application)
8. [Troubleshooting](#troubleshooting)

---

## Prerequisites

### Required Software

| Software | Version | Download Link |
|----------|---------|---------------|
| Python | 3.11+ | [python.org](https://www.python.org/downloads/) |
| Node.js | 18+ | [nodejs.org](https://nodejs.org/) |
| AWS CLI | 2.x | [AWS CLI Install](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html) |
| Git | Latest | [git-scm.com](https://git-scm.com/downloads) |

### Verify Installations

```bash
# Check Python version
python --version  # Should be 3.11+

# Check Node.js version
node --version    # Should be 18+

# Check npm version
npm --version

# Check AWS CLI
aws --version
```

### AWS Account Requirements

- An AWS account with permissions to:
  - Create DynamoDB tables
  - Create Cognito User Pools
  - Access Amazon Bedrock (Nova Pro model)
  - (Optional) Create AgentCore Memory resources

### Google Account Requirements

- A Google Cloud Platform account
- Access to Google Cloud Console

---

## Google OAuth Setup

### Step 1: Create a Google Cloud Project

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Click **Select a project** → **New Project**
3. Enter project name: `  `
4. Click **Create**

### Step 2: Enable Gmail API

1. In Google Cloud Console, go to **APIs & Services** → **Library**
2. Search for "Gmail API"
3. Click **Gmail API** → **Enable**

### Step 3: Configure OAuth Consent Screen (New Google Cloud Console UI)

The Google Cloud Console has a new navigation structure. Follow these steps:

#### 3.1 Configure Branding
1. In the left sidebar, click **Branding**
2. Fill in:
   - **App name**: `Email Agent Assistant`
   - **User support email**: Select your email from dropdown
3. Scroll down and add **Developer contact email**: Your email
4. Click **Save**

> 💡 Skip optional fields (logo, app domain, privacy policy, terms of service) for localhost development.

#### 3.2 Configure Audience
1. In the left sidebar, click **Audience**
2. Under **User type**, select **External**
3. Under **Publishing status**, keep it as **Testing**
4. Click **Save**

#### 3.3 Add Test Users
1. Still on the **Audience** page, scroll down to **Test users**
2. Click **+ Add users**
3. Enter your Gmail address (the one you'll use to test the app)
4. Click **Add**

> ⚠️ **Important**: Only test users listed here can access the app while in "Testing" mode.

#### 3.4 Configure Data Access (Scopes)
1. In the left sidebar, click **Data Access**
2. Click **Add or remove scopes**
3. In the dialog that appears:
   - **Option A**: Search for scopes in the filter box
   - **Option B**: Scroll down to **Manually add scopes** and paste these URLs one at a time:
     ```
     https://www.googleapis.com/auth/gmail.readonly
     https://www.googleapis.com/auth/userinfo.email
     https://www.googleapis.com/auth/userinfo.profile
     ```
4. Check the boxes next to each scope
5. Click **Update**

> 📝 **If you don't see Gmail scopes**: Make sure you enabled the Gmail API first (Step 2). Go back to **APIs & Services** → **Library** → search "Gmail API" → **Enable**.

#### 3.5 Verify Configuration
Your Data Access page should now show:
- **Non-sensitive scopes**: `userinfo.email`, `userinfo.profile`
- **Sensitive scopes**: `gmail.readonly`

### Step 4: Create OAuth Credentials

1. Go to **APIs & Services** → **Credentials**
2. Click **Create Credentials** → **OAuth client ID**
3. Select **Web application**
4. Configure:
   - **Name**: `Email Agent Web Client`
   - **Authorized JavaScript origins**: 
     - `http://localhost:3000`
   - **Authorized redirect URIs**:
     - `http://localhost:3000/auth/callback`
     - `http://localhost:8000/api/auth/callback`
5. Click **Create**
6. **Save the Client ID and Client Secret** - you'll need these later

```
📝 Note down:
- GOOGLE_CLIENT_ID: xxxxxxxxxxxx.apps.googleusercontent.com
- GOOGLE_CLIENT_SECRET: GOCSPX-xxxxxxxxxxxx
```

---

## AWS Infrastructure Setup

### Step 1: Configure AWS CLI

```bash
# Configure AWS credentials
aws configure

# Enter when prompted:
# AWS Access Key ID: YOUR_ACCESS_KEY
# AWS Secret Access Key: YOUR_SECRET_KEY
# Default region name: us-west-2
# Default output format: json
```

### Step 2: Enable Amazon Bedrock Model Access

1. Go to [Amazon Bedrock Console](https://console.aws.amazon.com/bedrock/)
2. Select region: **us-west-2** (Oregon)
3. Go to **Model access** in the left sidebar
4. Click **Manage model access**
5. Find **Amazon** → **Nova Pro** and check the box
6. Click **Request model access**
7. Wait for access to be granted (usually instant for Amazon models)

### Step 3: Deploy DynamoDB Tables

```bash
# Navigate to infrastructure directory
cd infrastructure/cloudformation
```

**Windows (PowerShell/CMD) - run as single line:**
```powershell
aws cloudformation deploy --template-file dynamodb-tables.yaml --stack-name email-agent-dynamodb-dev --parameter-overrides Environment=dev --region us-west-2
```

**macOS/Linux:**
```bash
aws cloudformation deploy \
  --template-file dynamodb-tables.yaml \
  --stack-name email-agent-dynamodb-dev \
  --parameter-overrides Environment=dev \
  --region us-west-2
```

**Verify tables were created:**
```bash
aws dynamodb list-tables --region us-west-2
```

Expected output:
```json
{
    "TableNames": [
        "email-agent-digests-dev",
        "email-agent-emails-dev",
        "email-agent-preferences-dev"
    ]
}
```

### Step 4: Create Amazon Cognito User Pool

**Windows (PowerShell/CMD) - run as single line:**
```powershell
aws cognito-idp create-user-pool --pool-name email-agent-users-dev --auto-verified-attributes email --username-attributes email --policies "PasswordPolicy={MinimumLength=8,RequireUppercase=true,RequireLowercase=true,RequireNumbers=true,RequireSymbols=false}" --region us-west-2
```

**macOS/Linux:**
```bash
aws cognito-idp create-user-pool \
  --pool-name email-agent-users-dev \
  --auto-verified-attributes email \
  --username-attributes email \
  --policies "PasswordPolicy={MinimumLength=8,RequireUppercase=true,RequireLowercase=true,RequireNumbers=true,RequireSymbols=false}" \
  --region us-west-2
```

📝 **Note the `Id` from the output** (looks like `us-west-2_xxxxxxxxx`)

**Create User Pool Client (replace YOUR_USER_POOL_ID):**

**Windows:**
```powershell
aws cognito-idp create-user-pool-client --user-pool-id YOUR_USER_POOL_ID --client-name email-agent-web-client --explicit-auth-flows ALLOW_USER_PASSWORD_AUTH ALLOW_REFRESH_TOKEN_AUTH --supported-identity-providers COGNITO --region us-west-2
```

**macOS/Linux:**
```bash
aws cognito-idp create-user-pool-client \
  --user-pool-id YOUR_USER_POOL_ID \
  --client-name email-agent-web-client \
  --explicit-auth-flows ALLOW_USER_PASSWORD_AUTH ALLOW_REFRESH_TOKEN_AUTH \
  --supported-identity-providers COGNITO \
  --region us-west-2
```

📝 **Note the `ClientId` from the output**

```
📝 Note down:
- COGNITO_USER_POOL_ID: us-west-2_xxxxxxxxx
- COGNITO_CLIENT_ID: xxxxxxxxxxxxxxxxxxxxxxxxxx
```

### Step 5: (Optional) Create AgentCore Memory

If you want conversation persistence:

```bash
# Install AgentCore CLI
pip install bedrock-agentcore-starter-toolkit

# Create memory resource (follow prompts)
agentcore memory create --name email-agent-memory
```

```
📝 Note down:
- AGENTCORE_MEMORY_ID: xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
```

---

## Backend Setup

### Step 1: Navigate to Backend Directory

```bash
cd backend
```

### Step 2: Create Virtual Environment


**Windows:**
```bash
python -m venv .venv
.venv\Scripts\activate
```

**macOS/Linux:**
```bash
python -m venv .venv
source .venv/bin/activate
```

### Step 3: Install Dependencies

```bash
pip install -e ".[dev]"
```

### Step 4: Create Environment File

Create a `.env` file in the `backend/` directory:

```bash
# Copy the example file
copy .env.example .env   # Windows
# OR
cp .env.example .env     # macOS/Linux
```

Edit `.env` with your values:

```env
# AWS Configuration
AWS_REGION=us-west-2

# DynamoDB Tables (use -dev suffix for local development)
DYNAMODB_EMAILS_TABLE=email-agent-emails-dev
DYNAMODB_PREFERENCES_TABLE=email-agent-preferences-dev
DYNAMODB_DIGESTS_TABLE=email-agent-digests-dev

# Cognito Configuration (from Step 4 of AWS Setup)
COGNITO_USER_POOL_ID=us-west-2_xxxxxxxxx
COGNITO_CLIENT_ID=xxxxxxxxxxxxxxxxxxxxxxxxxx

# Google OAuth Configuration (from Google OAuth Setup)
GOOGLE_CLIENT_ID=xxxxxxxxxxxx.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=GOCSPX-xxxxxxxxxxxx
GOOGLE_REDIRECT_URI=http://localhost:3000/auth/callback

# AgentCore Configuration (optional - leave empty if not using)
AGENTCORE_MEMORY_ID=

# Bedrock Configuration
BEDROCK_MODEL_ID=amazon.nova-pro-v1:0
```

### Step 5: Verify Backend Setup

```bash
# Run tests to verify everything is configured correctly
pytest tests/ -v --tb=short

# You should see all tests passing
```

---

## Frontend Setup

### Step 1: Navigate to Frontend Directory

```bash
cd frontend
```

### Step 2: Install Dependencies

```bash
npm install
```

### Step 3: Create Environment File

Create a `.env.local` file in the `frontend/` directory:

```bash
# Copy the example file
copy .env.local.example .env.local   # Windows
# OR
cp .env.local.example .env.local     # macOS/Linux
```

Edit `.env.local` with your values:

```env
# Backend API URL
NEXT_PUBLIC_API_URL=http://localhost:8000

# Google OAuth Configuration (same as backend)
NEXT_PUBLIC_GOOGLE_CLIENT_ID=xxxxxxxxxxxx.apps.googleusercontent.com

# Session Configuration
NEXTAUTH_SECRET=your-random-secret-key-at-least-32-characters
NEXTAUTH_URL=http://localhost:3000
```

**Generate a secure NEXTAUTH_SECRET:**
```bash
# Using OpenSSL
openssl rand -base64 32

# Or use any random string generator
```

### Step 4: Verify Frontend Setup

```bash
# Build the frontend to check for errors
npm run build
```

---

## Running the Application

### Option 1: Run Both Services Manually

**Terminal 1 - Backend:**
```bash
cd backend
.venv\Scripts\activate   # Windows
# OR
source .venv/bin/activate  # macOS/Linux

uvicorn app.main:app --reload --port 8000
```

**Terminal 2 - Frontend:**
```bash
cd frontend
npm run dev
```

### Option 2: Using a Script (Windows)

Create `start-dev.bat` in the project root:

```batch
@echo off
echo Starting Email Agent Assistant...

start "Backend" cmd /k "cd backend && .venv\Scripts\activate && uvicorn app.main:app --reload --port 8000"
timeout /t 3
start "Frontend" cmd /k "cd frontend && npm run dev"

echo.
echo ========================================
echo Backend:  http://localhost:8000
echo Frontend: http://localhost:3000
echo API Docs: http://localhost:8000/docs
echo ========================================
```

### Option 3: Using a Script (macOS/Linux)

Create `start-dev.sh` in the project root:

```bash
#!/bin/bash
echo "Starting Email Agent Assistant..."

# Start backend in background
cd backend
source .venv/bin/activate
uvicorn app.main:app --reload --port 8000 &
BACKEND_PID=$!

# Wait for backend to start
sleep 3

# Start frontend
cd ../frontend
npm run dev &
FRONTEND_PID=$!

echo ""
echo "========================================"
echo "Backend:  http://localhost:8000"
echo "Frontend: http://localhost:3000"
echo "API Docs: http://localhost:8000/docs"
echo "========================================"
echo ""
echo "Press Ctrl+C to stop both services"

# Wait for Ctrl+C
trap "kill $BACKEND_PID $FRONTEND_PID" EXIT
wait
```

Make it executable:
```bash
chmod +x start-dev.sh
./start-dev.sh
```

---

## Testing the Application

### Access Points

| Service | URL | Description |
|---------|-----|-------------|
| Frontend | http://localhost:3000 | Main web application |
| Backend API | http://localhost:8000 | REST API |
| API Documentation | http://localhost:8000/docs | Swagger UI |
| API Redoc | http://localhost:8000/redoc | ReDoc documentation |

### Test the Authentication Flow

1. Open http://localhost:3000
2. Click **Login with Google**
3. Select your Google account (must be a test user added in OAuth consent screen)
4. Grant Gmail read permissions
5. You should be redirected to the dashboard

### Test API Endpoints

```bash
# Health check
curl http://localhost:8000/health

# Get OAuth URL (no auth required)
curl http://localhost:8000/api/auth/google/url

# List emails (requires auth token)
curl -H "Authorization: Bearer YOUR_TOKEN" http://localhost:8000/api/emails

# Get daily digest
curl -H "Authorization: Bearer YOUR_TOKEN" http://localhost:8000/api/digest
```

### Run Backend Tests

```bash
cd backend
pytest tests/ -v
```

---

## Troubleshooting

### Common Issues

#### 1. "Module not found" errors in backend

```bash
# Ensure virtual environment is activated
.venv\Scripts\activate  # Windows
source .venv/bin/activate  # macOS/Linux

# Reinstall dependencies
pip install -e ".[dev]"
```

#### 2. AWS credentials not found

```bash
# Verify AWS configuration
aws sts get-caller-identity

# If error, reconfigure
aws configure
```

#### 3. DynamoDB tables not found

```bash
# Check if tables exist
aws dynamodb list-tables --region us-west-2

# If not, redeploy CloudFormation
cd infrastructure/cloudformation
aws cloudformation deploy \
  --template-file dynamodb-tables.yaml \
  --stack-name email-agent-dynamodb-dev \
  --parameter-overrides Environment=dev
```

#### 4. Google OAuth "redirect_uri_mismatch" error

- Verify redirect URIs in Google Cloud Console match exactly:
  - `http://localhost:3000/auth/callback`
- Check there are no trailing slashes
- Ensure you're using the correct Client ID

#### 5. Bedrock "Access Denied" error

- Verify model access is enabled in Bedrock console
- Check AWS credentials have Bedrock permissions
- Ensure you're using the correct region (us-west-2)

#### 6. Frontend build errors

```bash
cd frontend
rm -rf node_modules .next
npm install
npm run build
```

#### 7. CORS errors in browser

The backend is configured to allow localhost origins. If you see CORS errors:
- Ensure backend is running on port 8000
- Ensure frontend is running on port 3000
- Check browser console for specific error messages

### Getting Help

1. Check the API documentation at http://localhost:8000/docs
2. Review backend logs in the terminal running uvicorn
3. Check browser developer console for frontend errors
4. Review CloudWatch logs for AWS service issues

---

## Environment Variables Reference

### Backend (.env)

| Variable | Required | Description | Example |
|----------|----------|-------------|---------|
| `AWS_REGION` | Yes | AWS region | `us-west-2` |
| `DYNAMODB_EMAILS_TABLE` | Yes | Emails table name | `email-agent-emails-dev` |
| `DYNAMODB_PREFERENCES_TABLE` | Yes | Preferences table name | `email-agent-preferences-dev` |
| `DYNAMODB_DIGESTS_TABLE` | Yes | Digests table name | `email-agent-digests-dev` |
| `COGNITO_USER_POOL_ID` | Yes | Cognito User Pool ID | `us-west-2_xxxxxxxxx` |
| `COGNITO_CLIENT_ID` | Yes | Cognito Client ID | `xxxxxxxxxx` |
| `GOOGLE_CLIENT_ID` | Yes | Google OAuth Client ID | `xxx.apps.googleusercontent.com` |
| `GOOGLE_CLIENT_SECRET` | Yes | Google OAuth Client Secret | `GOCSPX-xxx` |
| `GOOGLE_REDIRECT_URI` | Yes | OAuth redirect URI | `http://localhost:3000/auth/callback` |
| `AGENTCORE_MEMORY_ID` | No | AgentCore Memory ID | `uuid` |
| `BEDROCK_MODEL_ID` | Yes | Bedrock model ID | `amazon.nova-pro-v1:0` |

### Frontend (.env.local)

| Variable | Required | Description | Example |
|----------|----------|-------------|---------|
| `NEXT_PUBLIC_API_URL` | Yes | Backend API URL | `http://localhost:8000` |
| `NEXT_PUBLIC_GOOGLE_CLIENT_ID` | Yes | Google OAuth Client ID | `xxx.apps.googleusercontent.com` |
| `NEXTAUTH_SECRET` | Yes | Session encryption key | Random 32+ char string |
| `NEXTAUTH_URL` | Yes | Frontend URL | `http://localhost:3000` |

---

## Quick Reference Commands

```bash
# Start backend
cd backend && .venv\Scripts\activate && uvicorn app.main:app --reload

# Start frontend
cd frontend && npm run dev

# Run backend tests
cd backend && pytest tests/ -v

# Build frontend
cd frontend && npm run build

# Deploy DynamoDB tables
aws cloudformation deploy --template-file infrastructure/cloudformation/dynamodb-tables.yaml --stack-name email-agent-dynamodb-dev --parameter-overrides Environment=dev

# Check AWS identity
aws sts get-caller-identity

# List DynamoDB tables
aws dynamodb list-tables --region us-west-2
```

---

## Architecture Overview

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   Next.js       │────▶│   FastAPI       │────▶│   Amazon        │
│   Frontend      │     │   Backend       │     │   Bedrock       │
│   :3000         │     │   :8000         │     │   (Nova Pro)    │
└─────────────────┘     └─────────────────┘     └─────────────────┘
        │                       │                       
        │                       ▼                       
        │               ┌─────────────────┐            
        │               │   DynamoDB      │            
        │               │   (3 tables)    │            
        │               └─────────────────┘            
        │                       │                       
        ▼                       ▼                       
┌─────────────────┐     ┌─────────────────┐            
│   Google        │     │   Amazon        │            
│   OAuth         │     │   Cognito       │            
└─────────────────┘     └─────────────────┘            
```

---

Happy coding! 🚀
