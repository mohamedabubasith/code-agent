from pydantic_settings import BaseSettings
from typing import Optional
from functools import lru_cache

class Settings(BaseSettings):
    """Application configuration"""
    
    # NVIDIA API Configuration
    NVIDIA_API_KEY: str
    NVIDIA_BASE_URL: str = "https://integrate.api.nvidia.com/v1"
    
    # Model Configuration
    MODEL_PLANNER: str = "meta/llama-3.3-70b-instruct"
    MODEL_EXECUTOR: str = "meta/llama-3.1-70b-instruct"
    MODEL_CORRECTOR: str = "deepseek-ai/deepseek-r1"
    
    # Agent Configuration
    MAX_RETRIES: int = 3
    CODE_TIMEOUT: int = 30
    LLM_TIMEOUT: int = 60
    MAX_TOKENS: int = 4096
    TEMPERATURE: float = 0.3
    
    # File System
    OUTPUT_BASE_DIR: str = "outputs"
    
    # WebSocket
    WS_HEARTBEAT_INTERVAL: int = 30
    WS_MESSAGE_QUEUE_SIZE: int = 100
    
    # API
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    API_CORS_ORIGINS: list = ["http://localhost:3000"]
    
    # Logging
    LOG_LEVEL: str = "INFO"
    
    class Config:
        env_file = ".env"
        case_sensitive = True

@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()
