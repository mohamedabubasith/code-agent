from openai import OpenAI, AsyncOpenAI
from typing import List, Dict, Optional, AsyncIterator
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
import asyncio

from ..core.config import get_settings
from ..core.exceptions import LLMAPIError
from ..core.logging_config import get_logger

logger = get_logger(__name__)


class LLMService:
    """
    Service for interacting with NVIDIA LLM APIs using OpenAI SDK
    Uses NVIDIA's OpenAI-compatible endpoint
    """
    
    def __init__(self):
        self.settings = get_settings()
        
        # Initialize OpenAI client with NVIDIA endpoint
        self.client = OpenAI(
            api_key=self.settings.NVIDIA_API_KEY,
            base_url=self.settings.NVIDIA_BASE_URL
        )
        
        # Async client for streaming
        self.async_client = AsyncOpenAI(
            api_key=self.settings.NVIDIA_API_KEY,
            base_url=self.settings.NVIDIA_BASE_URL
        )
        
        logger.info("LLM Service initialized with NVIDIA API")
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type(LLMAPIError),
        reraise=True
    )
    def chat_completion(
        self,
        model: str,
        messages: List[Dict[str, str]],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        stream: bool = False
    ) -> str:
        """
        Send synchronous chat completion request
        
        Args:
            model: Model identifier (e.g., "meta/llama-3.1-70b-instruct")
            messages: List of message dicts with 'role' and 'content'
            temperature: Sampling temperature (0-1)
            max_tokens: Maximum tokens to generate
            stream: Whether to stream response (not used in sync mode)
            
        Returns:
            Generated text response
            
        Raises:
            LLMAPIError: If API call fails
        """
        try:
            logger.info(f"Calling NVIDIA API: model={model}, messages={len(messages)}")
            
            response = self.client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=temperature or self.settings.TEMPERATURE,
                max_tokens=max_tokens or self.settings.MAX_TOKENS,
                stream=False
            )
            
            content = response.choices[0].message.content
            
            # Log token usage if available
            if hasattr(response, 'usage') and response.usage:
                logger.info(
                    f"Token usage - Prompt: {response.usage.prompt_tokens}, "
                    f"Completion: {response.usage.completion_tokens}, "
                    f"Total: {response.usage.total_tokens}"
                )
            
            logger.info(f"Response received: {len(content)} chars")
            return content
            
        except Exception as e:
            error_msg = self._parse_error(e)
            logger.error(f"NVIDIA API error: {error_msg}")
            raise LLMAPIError(error_msg)
    
    async def chat_completion_async(
        self,
        model: str,
        messages: List[Dict[str, str]],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None
    ) -> str:
        """
        Send asynchronous chat completion request
        
        Args:
            model: Model identifier
            messages: List of message dicts
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            
        Returns:
            Generated text response
            
        Raises:
            LLMAPIError: If API call fails
        """
        try:
            logger.info(f"Async calling NVIDIA API: model={model}")
            
            response = await self.async_client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=temperature or self.settings.TEMPERATURE,
                max_tokens=max_tokens or self.settings.MAX_TOKENS,
                stream=False
            )
            
            content = response.choices[0].message.content
            logger.info(f"Async response received: {len(content)} chars")
            return content
            
        except Exception as e:
            error_msg = self._parse_error(e)
            logger.error(f"Async NVIDIA API error: {error_msg}")
            raise LLMAPIError(error_msg)
    
    async def chat_completion_stream(
        self,
        model: str,
        messages: List[Dict[str, str]],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None
    ) -> AsyncIterator[str]:
        """
        Stream chat completion response (for real-time code generation)
        
        Args:
            model: Model identifier
            messages: List of message dicts
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            
        Yields:
            Text chunks as they arrive
            
        Raises:
            LLMAPIError: If API call fails
        """
        try:
            logger.info(f"Streaming from NVIDIA API: model={model}")
            
            stream = await self.async_client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=temperature or self.settings.TEMPERATURE,
                max_tokens=max_tokens or self.settings.MAX_TOKENS,
                stream=True
            )
            
            async for chunk in stream:
                if chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
            
            logger.info("Stream completed")
            
        except Exception as e:
            error_msg = self._parse_error(e)
            logger.error(f"Streaming error: {error_msg}")
            raise LLMAPIError(error_msg)
    
    def get_model_for_task(self, task_type: str) -> str:
        """
        Get appropriate model for task type
        
        Args:
            task_type: One of 'planning', 'generation', 'correction'
            
        Returns:
            Model identifier string
        """
        model_map = {
            "planning": self.settings.MODEL_PLANNER,
            "generation": self.settings.MODEL_EXECUTOR,
            "correction": self.settings.MODEL_CORRECTOR
        }
        return model_map.get(task_type, self.settings.MODEL_EXECUTOR)
    
    def list_available_models(self) -> List[str]:
        """
        List available models from NVIDIA API
        
        Returns:
            List of model identifiers
        """
        try:
            models = self.client.models.list()
            return [model.id for model in models.data]
        except Exception as e:
            logger.error(f"Failed to list models: {str(e)}")
            return []
    
    def _parse_error(self, error: Exception) -> str:
        """Parse error message from OpenAI SDK exception"""
        error_str = str(error)
        
        # Handle common error types
        if "timeout" in error_str.lower():
            return f"API timeout after {self.settings.LLM_TIMEOUT}s"
        elif "rate limit" in error_str.lower():
            return "Rate limit exceeded. Please wait and try again."
        elif "authentication" in error_str.lower():
            return "Authentication failed. Check your API key."
        elif "invalid" in error_str.lower():
            return f"Invalid request: {error_str}"
        else:
            return f"API error: {error_str}"
    
    def close(self):
        """Close client connections"""
        if hasattr(self.client, 'close'):
            self.client.close()
        if hasattr(self.async_client, 'close'):
            asyncio.run(self.async_client.close())
        logger.info("LLM Service closed")
