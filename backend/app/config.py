import os
from typing import Optional
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # API Keys
    openai_api_key: str
    anthropic_api_key: Optional[str] = None
    
    # Convex Configuration
    convex_url: str = "https://affable-deer-857.convex.cloud"
    
    # File Storage
    upload_dir: str = "./uploads"
    temp_dir: str = "./temp"
    max_file_size: int = 500 * 1024 * 1024  # 500MB
    
    # Server Config
    host: str = "0.0.0.0"
    port: int = 8000
    workers: int = 1
    
    # CORS
    allowed_origins: list = ["http://localhost:3000", "http://localhost:5173"]
    
    # Demo Mode
    demo_mode: bool = True
    demo_video_path: str = "./demo/videos"
    
    class Config:
        env_file = ".env"
        case_sensitive = False

settings = Settings()

# Ensure directories exist
os.makedirs(settings.upload_dir, exist_ok=True)
os.makedirs(settings.temp_dir, exist_ok=True)
os.makedirs(settings.demo_video_path, exist_ok=True)
