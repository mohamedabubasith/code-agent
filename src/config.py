import os
from dotenv import load_dotenv

load_dotenv()

class Settings:
    # NVIDIA API
    NVIDIA_API_KEY = os.getenv("NVIDIA_API_KEY")
    NVIDIA_BASE_URL = os.getenv("NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1")
    NVIDIA_MODEL = os.getenv("NVIDIA_MODEL", "meta/llama-3.3-70b-instruct")
    
    # Project Settings
    GENERATED_PROJECTS_FOLDER = os.getenv("GENERATED_PROJECTS_FOLDER", "generated_projects")
    MAX_FIX_ATTEMPTS = int(os.getenv("MAX_FIX_ATTEMPTS", "3"))
    CODE_EXECUTION_TIMEOUT = int(os.getenv("CODE_EXECUTION_TIMEOUT", "10"))
    
    # CORS Settings
    CORS_ORIGINS = ["http://localhost:3000", "http://localhost:5173"]

settings = Settings()
