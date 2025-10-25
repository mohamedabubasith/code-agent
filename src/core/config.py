from pydantic_settings import BaseSettings
from typing import Optional
from functools import lru_cache

class Settings():
    """Application configuration"""
    
    # NVIDIA API Configuration
    NVIDIA_API_KEY: str = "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"
    NVIDIA_BASE_URL: str = "https://integrate.api.nvidia.com/v1"
    
    # Model Configuration
    MODEL_PLANNER: str = "meta/llama-4-maverick-17b-128e-instruct"
    MODEL_EXECUTOR: str = "qwen/qwen3-coder-480b-a35b-instruct"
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
    API_CORS_ORIGINS: list = ["*"]
    
    # Logging
    LOG_LEVEL: str = "INFO"
    
    # class Config:
    #     env_file = ".env"
    #     case_sensitive = True

def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()
