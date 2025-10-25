from abc import ABC, abstractmethod
from typing import Optional
from ..services.llm_service import LLMService
from ..core.logging_config import get_logger

class BaseAgent(ABC):
    """
    Abstract base class for all agents
    Provides common functionality and interface
    """
    
    def __init__(self, llm_service: LLMService):
        self.llm_service = llm_service
        self.logger = get_logger(self.__class__.__name__)
    
    @abstractmethod
    def execute(self, *args, **kwargs):
        """Execute the agent's primary task"""
        pass
    
    def log_start(self, task: str):
        """Log task start"""
        self.logger.info(f"Starting: {task}")
    
    def log_complete(self, task: str):
        """Log task completion"""
        self.logger.info(f"Completed: {task}")
    
    def log_error(self, task: str, error: Exception):
        """Log task error"""
        self.logger.error(f"Failed: {task} - {str(error)}")
