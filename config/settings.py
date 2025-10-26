from pydantic_settings import BaseSettings
from dotenv import load_dotenv

load_dotenv()


class Settings(BaseSettings):
    """Application settings from environment variables"""
    
    nvidia_api_key: str
    nvidia_base_url: str = "https://integrate.api.nvidia.com/v1"
    nvidia_model: str = "meta/llama-3.3-70b-instruct"
    generated_projects_dir: str = "./generated_projects"
    
    # Retry configuration
    max_retries: int = 3
    max_iterations: int = 3
    retry_delay: float = 1.0
    
    # Validation strictness
    strict_validation: bool = True
    validate_syntax: bool = True
    
    # Timeout settings - INCREASED
    llm_timeout: int = 120  # Increased from 60 to 120 seconds
    structure_generation_timeout: int = 180  # Special timeout for structure generation
    websocket_ping_interval: int = 20
    websocket_ping_timeout: int = 120
    
    # Agent settings
    agent_max_loops: int = 5
    enable_function_calling: bool = True
    enable_mcp: bool = False
    
    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()
