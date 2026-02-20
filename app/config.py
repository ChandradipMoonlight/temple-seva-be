"""Application configuration"""
from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings"""

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False)

    # Application
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"
    API_PREFIX: str = "/api"
    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:8080"

    # Database
    DATABASE_URL: str = "postgresql://user:pass@localhost/templeseva"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # Message Queue
    MESSAGE_QUEUE_TYPE: str = "rabbitmq"  # or 'kafka'
    RABBITMQ_URL: str = "amqp://guest:guest@localhost:5672/"
    RABBITMQ_EXCHANGE: str = "templeseva"
    RABBITMQ_QUEUE_OCR: str = "ocr_tasks"
    RABBITMQ_QUEUE_EXCEL: str = "excel_tasks"
    RABBITMQ_QUEUE_BULK: str = "bulk_tasks"
    RABBITMQ_QUEUE_EMAIL: str = "email_tasks"
    RABBITMQ_QUEUE_BANK: str = "bank_import_tasks"
    KAFKA_BOOTSTRAP_SERVERS: str = "localhost:9092"
    KAFKA_TOPIC_OCR: str = "ocr_tasks"
    KAFKA_TOPIC_EXCEL: str = "excel_tasks"
    KAFKA_TOPIC_BULK: str = "bulk_tasks"
    KAFKA_TOPIC_EMAIL: str = "email_tasks"
    KAFKA_TOPIC_BANK: str = "bank_import_tasks"

    # OCR
    GOOGLE_CLOUD_PROJECT_ID: str = ""
    GOOGLE_APPLICATION_CREDENTIALS: str = ""

    # Storage
    STORAGE_TYPE: str = "local"  # local, s3, supabase
    STORAGE_LOCAL_PATH: str = "./uploads"
    AWS_ACCESS_KEY_ID: str = ""
    AWS_SECRET_ACCESS_KEY: str = ""
    AWS_S3_BUCKET: str = ""
    AWS_REGION: str = "us-east-1"
    SUPABASE_URL: str = ""
    SUPABASE_KEY: str = ""

    # JWT
    JWT_SECRET_KEY: str = "change-me-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRATION_HOURS: int = 24

    # Email
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    EMAIL_FROM: str = "noreply@templeseva.com"

    # Worker
    WORKER_CONCURRENCY: int = 4
    MAX_RETRIES: int = 3

    @property
    def cors_origins_list(self) -> List[str]:
        """Get CORS origins as list"""
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",")]

    @property
    def database_url_async(self) -> str:
        """Get async database URL"""
        return self.DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://")


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()
