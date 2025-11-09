from typing import Dict, Any
from src.agents.base_agent import BaseAgent

class CoderAgent(BaseAgent):
    """Agent responsible for code generation"""
    
    def __init__(self, llm):
        system_prompt = """You are an expert Python developer.
Your role is to generate clean, well-documented, production-ready Python code.
Always include type hints, error handling, and docstrings.

CRITICAL RULES:
- NEVER use input() or raw_input() functions
- NEVER create infinite loops (while True)
- All code must be non-interactive and complete execution naturally
- Use hardcoded test data to demonstrate functionality
- Programs must finish within 5 seconds

Return ONLY the code, no explanations or markdown formatting."""
        super().__init__(llm, "Coder", system_prompt)
    
    async def execute(self, task: Dict[str, Any]) -> Dict[str, Any]:
        filename = task.get('filename', '')
        purpose = task.get('purpose', '')
        dependencies = task.get('dependencies', [])
        
        prompt = f"""Generate production-ready Python code for:

File: {filename}
Purpose: {purpose}
Dependencies: {', '.join(dependencies) if dependencies else 'None'}

Requirements:
1. Clean, well-documented code with docstrings
2. Type hints where applicable
3. Error handling
4. MUST BE NON-INTERACTIVE - No input() or while True loops
5. Use hardcoded test values to demonstrate functionality
6. Code must complete and exit naturally
7. Include example usage with test data at the end

CRITICAL: If this is a main/demo file:
- Use hardcoded example data
- Print results to show functionality
- DO NOT wait for user input
- DO NOT run infinite loops

Only return the Python code, no markdown blocks or explanations."""

        try:
            response = await self.llm.ainvoke([
                {"role": "system", "content": self.system_prompt},
                {"role": "user", "content": prompt}
            ])
            
            # Clean up code (remove markdown if present)
            code = response.content
            if "```python" in code:
                code = code.split("```python")[1].split("```")[0].strip()
            elif "```" in code:
                code = code.split("```")[1].split("```")[0].strip()
            
            return {
                "status": "success",
                "filename": filename,
                "code": code,
                "agent": self.name
            }
        except Exception as e:
            return {
                "status": "error",
                "error": str(e),
                "agent": self.name
            }
