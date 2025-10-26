import asyncio
from typing import Callable, Any, Dict
from config import settings


class RetryService:
    """Service for retry logic with exponential backoff"""
    
    @staticmethod
    async def retry_with_backoff(
        func: Callable,
        max_retries: int = None,
        retry_delay: float = None,
        custom_timeout: int = None,  # ADD THIS
        **kwargs
    ) -> Dict[str, Any]:
        """Retry function with exponential backoff"""
        max_retries = max_retries or settings.max_retries
        retry_delay = retry_delay or settings.retry_delay
        
        for attempt in range(max_retries):
            try:
                # Pass custom_timeout if provided
                if custom_timeout and 'custom_timeout' in func.__code__.co_varnames:
                    result = await func(custom_timeout=custom_timeout, **kwargs)
                else:
                    result = await func(**kwargs)
                    
                return {
                    "success": True,
                    "result": result,
                    "attempts": attempt + 1
                }
            except Exception as e:
                print(f"Retry attempt {attempt + 1} failed: {str(e)}")
                if attempt == max_retries - 1:
                    return {
                        "success": False,
                        "error": str(e),
                        "attempts": attempt + 1
                    }
                
                # Exponential backoff
                wait_time = retry_delay * (2 ** attempt)
                await asyncio.sleep(wait_time)
        
        return {
            "success": False,
            "error": "Max retries exceeded",
            "attempts": max_retries
        }

