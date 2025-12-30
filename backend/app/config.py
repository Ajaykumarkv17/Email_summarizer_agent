"""Application configuration."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # AWS Configuration
    aws_region: str = "us-west-2"
    
    # DynamoDB Tables
    dynamodb_emails_table: str = "email-agent-emails"
    dynamodb_preferences_table: str = "email-agent-preferences"
    dynamodb_digests_table: str = "email-agent-digests"
    
    # Cognito Configuration
    cognito_user_pool_id: str = ""
    cognito_client_id: str = ""
    
    # Google OAuth Configuration
    google_client_id: str = ""
    google_client_secret: str = ""
    google_redirect_uri: str = "http://localhost:3000/auth/callback"
    
    # AgentCore Configuration
    agentcore_memory_id: str = ""
    
    # Bedrock Configuration
    bedrock_model_id: str = "amazon.nova-pro-v1:0"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
