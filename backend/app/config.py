import os
from typing import Optional
try:
    from pydantic_settings import BaseSettings
except ImportError:
    from pydantic import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # API Configuration
    app_name: str = "AI Video Editor"
    app_version: str = "1.0.0"
    debug: bool = False
    
    # Server Configuration
    host: str = "0.0.0.0"
    port: int = 8000
    workers: int = 1
    
    # Database Configuration (using Convex instead)
    database_url: str = "sqlite:///./videos.db"  # Fallback, we use Convex
    
    # Convex Configuration
    convex_url: str = "https://affable-deer-857.convex.cloud"
    convex_http_url: str = "https://affable-deer-857.convex.site"
    
    # OpenAI Configuration
    openai_api_key: str
    openai_model: str = "gpt-4"
    whisper_model: str = "base"  # tiny, base, small, medium, large
    
    # Optional API Keys (for future use)
    anthropic_api_key: Optional[str] = None
    vapi_api_key: Optional[str] = None
    
    # File Storage Configuration
    upload_dir: str = "./uploads"
    temp_dir: str = "./temp"
    max_file_size: int = 500 * 1024 * 1024  # 500MB
    allowed_extensions: list[str] = ["mp4", "mov", "avi", "mkv", "webm"]
    
    # Processing Configuration
    max_concurrent_transcriptions: int = 2
    transcription_timeout: int = 3600  # 1 hour
    
    # Redis Configuration (for task queuing)
    redis_url: str = "redis://localhost:6379"
    
    # Security Configuration
    secret_key: str = "your-secret-key-change-in-production"
    access_token_expire_minutes: int = 30
    
    # CORS Configuration
    cors_origins: list[str] = [
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173"
    ]
    
    # Logging Configuration
    log_level: str = "INFO"
    log_format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    class Config:
        env_file = ".env"
        case_sensitive = False
        extra = "ignore"  # Ignore extra fields in .env


# Global settings instance
settings = Settings()


def get_settings() -> Settings:
    """Dependency to get settings instance."""
    return settings


def ensure_directories():
    """Ensure required directories exist."""
    os.makedirs(settings.upload_dir, exist_ok=True)
    os.makedirs(settings.temp_dir, exist_ok=True)
    os.makedirs("./logs", exist_ok=True)


def validate_settings():
    """Validate critical settings."""
    if not settings.openai_api_key:
        raise ValueError("OPENAI_API_KEY environment variable is required")
    
    if not os.path.exists(settings.upload_dir):
        try:
            os.makedirs(settings.upload_dir, exist_ok=True)
        except Exception as e:
            raise ValueError(f"Cannot create upload directory: {e}")
    
    if not os.path.exists(settings.temp_dir):
        try:
            os.makedirs(settings.temp_dir, exist_ok=True)
        except Exception as e:
            raise ValueError(f"Cannot create temp directory: {e}")
