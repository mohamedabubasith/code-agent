from agents.base_agent import BaseAgent
from typing import List


class ErrorCorrectorAgent(BaseAgent):
    """Agent for correcting code errors using Haystack Agent"""
    
    def __init__(self):
        super().__init__(temperature=0.2)
    
    def get_system_prompt(self) -> str:
        return """You are an expert error correction agent.

### TASK
Fix code errors while maintaining functionality.

### REQUIREMENTS
- Output ONLY corrected code
- Fix the specific error
- Maintain original functionality
- Ensure code is executable
- Add comments explaining the fix
"""
    
    def get_tools(self) -> List:
        """Tools for error correction"""
        # Future: Add linting, testing tools via MCP
        return []
    
    async def execute(self, code: str, error: str, iteration: int) -> str:
        """Fix code based on error"""
        prompt = f"""
ORIGINAL CODE:
{code}

ERROR (Attempt {iteration}):
{error}

Analyze the error and provide the corrected code.
Add a comment explaining what was fixed.
"""
        
        response = await self.run_with_timeout(prompt)
        
        text = self.extract_text_from_response(response)
        
        return self.clean_code(text)
