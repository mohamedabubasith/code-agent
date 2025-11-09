from abc import ABC, abstractmethod
from typing import Dict, Any, List
from src.models.schemas import AgentMessage

class BaseAgent(ABC):
    """Base class for all agents"""
    
    def __init__(self, llm, name: str, system_prompt: str):
        self.llm = llm
        self.name = name
        self.system_prompt = system_prompt
        self.memory: List[AgentMessage] = []
    
    @abstractmethod
    async def execute(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Execute agent-specific logic"""
        pass
    
    def add_to_memory(self, message: AgentMessage):
        """Store context for multi-turn interactions"""
        self.memory.append(message)
    
    def clear_memory(self):
        """Clear agent memory"""
        self.memory = []
