from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application settings"""

    # AWS Configuration
    aws_region: str = "us-east-1"
    s3_bucket_name: str = "healthcare-audio-recordings"
    dynamodb_encounters_table: str = "HealthcareEncounters"
    dynamodb_patients_table: str = "HealthcarePatients"
    dynamodb_providers_table: str = "HealthcareProviders"

    # Cognito Configuration
    cognito_user_pool_id: Optional[str] = None
    cognito_app_client_id: Optional[str] = None

    # API Configuration
    api_title: str = "Healthcare Audio Transcription API"
    api_version: str = "1.0.0"
    api_description: str = "API for recording and transcribing patient encounters"

    # CORS Configuration
    cors_origins: list = [
        "http://localhost:3000",
        "http://localhost:8000",
    ]

    # Security
    secret_key: str = "your-secret-key-change-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    # Environment
    environment: str = "development"
    debug: bool = True

    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()
