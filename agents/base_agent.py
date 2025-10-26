from abc import ABC, abstractmethod
from haystack.components.generators.chat import OpenAIChatGenerator
from haystack_experimental.components.agents import Agent
from haystack.dataclasses import ChatMessage
from haystack.utils import Secret
from config import settings
from typing import Any, Dict, List, Optional
import asyncio
import json


class BaseAgent(ABC):
    """Base class for all agents using Haystack Agent framework"""
    
    def __init__(self, temperature: float = 0.2):
        self.temperature = temperature
        self.generator = self._create_generator()
        self.agent = self._create_agent()
    
    def _create_generator(self) -> OpenAIChatGenerator:
        """Create OpenAI-compatible generator for NVIDIA"""
        return OpenAIChatGenerator(
            api_key=Secret.from_token(settings.nvidia_api_key),
            api_base_url=settings.nvidia_base_url,
            model=settings.nvidia_model,
            generation_kwargs={
                "temperature": self.temperature,
                "max_tokens": 4096
            }
        )
    
    def _create_agent(self) -> Agent:
        """Create Haystack Agent with generator"""
        return Agent(
            chat_generator=self.generator,
            system_prompt=self.get_system_prompt(),
            tools=self.get_tools()
        )
    
    def extract_text_from_response(self, response: Dict[str, Any]) -> str:
        """Universal method to extract text from Haystack Agent response"""
        text = self.extract_text_from_response(response)
        return text if text else "No response generated"
    
    async def run_with_timeout(self, prompt: str, custom_timeout: int = None) -> Dict[str, Any]:
        """Run agent with timeout protection"""
        loop = asyncio.get_event_loop()
        timeout = custom_timeout or settings.llm_timeout
        
        try:
            # Haystack Agent.run() expects messages parameter
            messages = [ChatMessage.from_user(prompt)]
            
            # Run agent in executor with timeout
            response = await asyncio.wait_for(
                loop.run_in_executor(None, self.agent.run, messages),
                timeout=timeout
            )
            return response
        except asyncio.TimeoutError:
            raise TimeoutError(f"Agent call timed out after {timeout} seconds")
        except Exception as e:
            print(f"Agent execution error: {e}")
            raise


    @abstractmethod
    async def execute(self, **kwargs) -> Any:
        """Execute agent task"""
        pass
    
    @abstractmethod
    def get_system_prompt(self) -> str:
        """Get system prompt for this agent"""
        pass
    
    def get_tools(self) -> List:
        """Get tools for this agent (override in subclasses if needed)"""
        return []
    
    def extract_json_from_text(self, text: str) -> str:
        """Extract JSON content from markdown code blocks"""
        if "```json" in text:
            text = text.split("```json", 1)[1].split("```", 1)[0].strip()
        elif "```" in text:
            parts = text.split("```")
            if len(parts) >= 3:
                text = parts[1].strip()
            else:
                text = parts[-1].strip()
        return text
    
    def clean_code(self, code: str) -> str:
        """Remove markdown code blocks and extract pure code"""
        if "```python" in code:
            parts = code.split("```")
            code = parts[1].split("```", 1)[0] if len(parts) > 1 else code
        elif "```" in code:
            parts = code.split("```", 2)
            if len(parts) >= 3:
                code = parts[1]
            else:
                code = parts[-1]
        return code.strip()
