import os
from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    database_url: str = "postgresql://gateway_user:gateway_pass@postgres:5432/payment_gateway"
    redis_url: str = "redis://redis:6379/0"
    secret_key: str = "your-secret-key-change-in-production"
    algorithm: str = "HS256"
    environment: str = "development"
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    celery_broker_url: str = "redis://redis:6379/1"
    celery_result_backend: str = "redis://redis:6379/2"
    
    # Test mode settings
    test_mode: bool = False
    test_processing_delay: int = 1000  # milliseconds
    test_payment_success: bool = True
    webhook_retry_intervals_test: bool = False
    
    class Config:
        env_file = ".env"
        case_sensitive = False

settings = Settings()
