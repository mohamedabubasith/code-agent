from agents.base_agent import BaseAgent
from models import ProjectPlan
from typing import List


class CodeGeneratorAgent(BaseAgent):
    """Agent for generating production-ready code using Haystack Agent"""
    
    def __init__(self):
        super().__init__(temperature=0.1)
    
    def get_system_prompt(self) -> str:
        return """You are a senior Python developer creating production-grade code.

### REQUIREMENTS
- Type hints for ALL functions
- Comprehensive error handling
- Proper logging
- Security best practices
- Pydantic validation
- Complete, executable code

Generate code that is immediately production-ready."""
    
    def get_tools(self) -> List:
        """Tools for code generation"""
        # Future: Add code analysis, linting tools via MCP
        return []
    
    async def execute(self, plan: ProjectPlan, file_path: str, user_request: str) -> str:
        """Generate code for specific file"""
        prompt = f"""
PROJECT: {plan.project_name}
DESCRIPTION: {plan.description}
DEPENDENCIES: {', '.join(plan.dependencies)}

FILE: {file_path}
REQUEST: {user_request}

Generate complete, production-ready Python code that:
1. Follows all coding standards
2. Includes error handling and logging
3. Uses proper type hints
4. Is secure and performant
5. Is immediately executable
"""
        
        response = await self.run_with_timeout(prompt)
        
        text = self.extract_text_from_response(response)
        
        return self.clean_code(text)
