from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    PROJECT_NAME: str = "Smart Training & Skills Management System"
    VERSION: str = "1.0.0"
    
    DATABASE_URL: str = "sqlite:///./training_system.db"
    
    SECRET_KEY: str = "your-secret-key-change-in-production-abc123xyz789"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours
    
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "qwen2.5:3b"
    
    class Config:
        env_file = ".env"


settings = Settings()
