import asyncio
from typing import Dict, Any
from src.agents.base_agent import BaseAgent
from src.tools.execution_tools import run_python_code
from src.tools.file_tools import write_file
from src.tools.code_validator import contains_blocking_code
from src.config import settings

class FixerAgent(BaseAgent):
    """Agent responsible for testing and fixing code"""
    
    def __init__(self, llm):
        system_prompt = """You are an expert Python debugger and code fixer.
Your role is to analyze errors, identify issues, and provide corrected code.

CRITICAL: 
- Remove ALL input() calls
- Remove infinite while True loops
- Make code non-interactive with test data
- Code must complete execution and exit

Always return ONLY the fixed code, no explanations or markdown formatting."""
        super().__init__(llm, "Fixer", system_prompt)
        self.max_attempts = settings.MAX_FIX_ATTEMPTS
    
    async def execute(self, task: Dict[str, Any]) -> Dict[str, Any]:
        filename = task.get('filename', '')
        code = task.get('code', '')
        
        try:
            # Validate code before execution
            has_blocking, reason = contains_blocking_code(code)
            if has_blocking:
                # Ask LLM to fix blocking code
                fix_prompt = f"""This code has blocking/interactive elements that must be removed:

File: {filename}
Issue: {reason}

Code:
{code}

Remove ALL interactive elements:
1. Replace input() with hardcoded test values
2. Remove while True loops or add proper exit conditions
3. Make it run non-interactively with example data

Return ONLY the fixed code."""

                response = await self.llm.ainvoke([
                    {"role": "system", "content": self.system_prompt},
                    {"role": "user", "content": fix_prompt}
                ])
                
                code = response.content
                if "```python" in code:
                    code = code.split("```python")[1].split("```")[0].strip()
                elif "```" in code:
                    code = code.split("```")[1].split("```")[0].strip()
            
            # Write initial code to file
            await asyncio.to_thread(write_file, filename, code)
            
            for attempt in range(self.max_attempts):
                # Run the code
                run_result = await asyncio.to_thread(run_python_code, filename)
                
                if run_result['success']:
                    return {
                        "status": "success",
                        "filename": filename,
                        "message": "Code executed successfully",
                        "output": run_result['output'],
                        "attempts": attempt + 1,
                        "agent": self.name
                    }
                
                # If timed out, make it non-interactive
                if "timed out" in run_result['error'].lower():
                    fix_prompt = f"""This code timed out because it's waiting for input or has infinite loops:

File: {filename}
Code:
{code}

Make it completely non-interactive:
1. Remove ALL input() calls - use hardcoded values
2. Remove infinite loops - add exit conditions
3. Add test data and print results

Return ONLY the fixed code."""
                else:
                    fix_prompt = f"""This code has an error. Fix it:

File: {filename}
Code:
{code}

Error:
{run_result['error']}

Return ONLY the fixed code, no explanations."""

                try:
                    response = await self.llm.ainvoke([
                        {"role": "system", "content": self.system_prompt},
                        {"role": "user", "content": fix_prompt}
                    ])
                    
                    code = response.content
                    if "```python" in code:
                        code = code.split("```python")[1].split("```")[0].strip()
                    elif "```" in code:
                        code = code.split("```")[1].split("```")[0].strip()
                    
                    await asyncio.to_thread(write_file, filename, code)
                    
                except Exception as e:
                    return {
                        "status": "error",
                        "error": f"Fix attempt failed: {str(e)}",
                        "agent": self.name,
                        "filename": filename
                    }
            
            return {
                "status": "failed",
                "filename": filename,
                "message": f"Failed after {self.max_attempts} attempts",
                "last_error": run_result['error'],
                "agent": self.name
            }
            
        except Exception as e:
            return {
                "status": "error",
                "error": f"Execution failed: {str(e)}",
                "agent": self.name,
                "filename": filename
            }
