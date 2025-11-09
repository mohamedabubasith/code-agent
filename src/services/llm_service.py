from langchain_openai import ChatOpenAI
from src.config import settings

def get_llm(streaming: bool = False):
    """Initialize and return LLM instance"""
    return ChatOpenAI(
        base_url=settings.NVIDIA_BASE_URL,
        model=settings.NVIDIA_MODEL,
        openai_api_key=settings.NVIDIA_API_KEY,
        temperature=0,
        streaming=streaming
    )
