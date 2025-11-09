import os
import uuid
from dotenv import load_dotenv

load_dotenv()

class Settings:
    # NVIDIA API
    NVIDIA_API_KEY = os.getenv("NVIDIA_API_KEY")
    NVIDIA_BASE_URL = os.getenv("NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1")
    NVIDIA_MODEL = os.getenv("NVIDIA_MODEL", "meta/llama-3.3-70b-instruct")
    
    # Project Settings
    BASE_PROJECTS_FOLDER = os.getenv("BASE_PROJECTS_FOLDER", "generated_projects")
    MAX_FIX_ATTEMPTS = int(os.getenv("MAX_FIX_ATTEMPTS", "5"))
    CODE_EXECUTION_TIMEOUT = int(os.getenv("CODE_EXECUTION_TIMEOUT", "15"))
    
    # CORS Settings
    CORS_ORIGINS = ["http://localhost:3000", "http://localhost:5173"]
    
    @staticmethod
    def get_user_folder(session_id: str) -> str:
        """Get user-specific folder path"""
        # This should return: generated_projects/SESSION_ID
        user_folder = os.path.join(Settings.BASE_PROJECTS_FOLDER, session_id)
        os.makedirs(user_folder, exist_ok=True)
        return user_folder
    
    @staticmethod
    def generate_session_id() -> str:
        """Generate unique session ID"""
        return str(uuid.uuid4())

settings = Settings()
