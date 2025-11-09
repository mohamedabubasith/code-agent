import asyncio, os
from typing import Dict, Any
from src.agents.base_agent import BaseAgent
from src.tools.execution_tools import run_python_code
from src.tools.file_tools import write_file, read_file
from src.config import settings

class FixerAgent(BaseAgent):
    """Agent responsible for testing and fixing code"""
    
    def __init__(self, llm):
        system_prompt = """You are an expert Python debugger and code fixer.
Analyze errors and provide corrected code that runs successfully.

RULES:
- Return ONLY the complete fixed Python code
- No markdown code blocks
- No explanations
- Fix ALL errors including imports, syntax, and runtime errors"""
        super().__init__(llm, "Fixer", system_prompt)
        self.max_attempts = settings.MAX_FIX_ATTEMPTS
    
    async def execute(self, task: Dict[str, Any]) -> Dict[str, Any]:
        filename = task.get('filename', '')
        code = task.get('code', '')
        base_folder = task.get('base_folder', settings.BASE_PROJECTS_FOLDER)
        
        print(f"[Fixer] Starting fixes for {filename} in {base_folder}")

        # Read all files in the folder for context
        all_files = {}
        try:
            for f in os.listdir(base_folder):
                if f.endswith('.py') and f != filename:
                    with open(os.path.join(base_folder, f), 'r') as file:
                        all_files[f] = file.read()
        except:
            pass
        
        try:
            # Write initial code
            await asyncio.to_thread(write_file, base_folder, filename, code)
            
            for attempt in range(self.max_attempts):
                print(f"[Fixer] Attempt {attempt + 1}/{self.max_attempts} for {filename}")
                
                # Run the code
                run_result = await asyncio.to_thread(run_python_code, base_folder, filename)
                
                if run_result['success']:
                    print(f"[Fixer] ✅ {filename} succeeded on attempt {attempt + 1}")
                    return {
                        "status": "success",
                        "filename": filename,
                        "message": "Code executed successfully",
                        "output": run_result['output'],
                        "attempts": attempt + 1,
                        "agent": self.name
                    }
                
                # If failed, log and try to fix
                error = run_result['error']
                print(f"[Fixer] ❌ Attempt {attempt + 1} failed with error:")
                print(f"[Fixer] Error: {error}")  # Print full error
                print(f"[Fixer] Output: {run_result.get('output', 'No output')}")  # Also print output

                
                if attempt < self.max_attempts - 1:
                    # Build context with other files
                    context = ""
                    if all_files:
                        context = "\n\nOther files in the project:\n"
                        for fname, fcode in all_files.items():
                            context += f"\n--- {fname} ---\n{fcode[:500]}...\n"
                    # Generate fix
                    fix_prompt = f"""Fix this Python code that has errors:

File: {filename}

Current Code:
{code}

Error Message:
{error}

Output (if any):
{run_result.get('output', 'No output')}
{context}

IMPORTANT: 
- If error mentions missing imports from other files, define those classes/functions in THIS file
- Make this file standalone and runnable
- Include all necessary imports and definitions

Return ONLY the complete fixed Python code. No markdown, no explanations."""

                    try:
                        print(f"[Fixer] Requesting fix from LLM...")
                        response = await self.llm.ainvoke([
                            {"role": "system", "content": self.system_prompt},
                            {"role": "user", "content": fix_prompt}
                        ])
                        
                        # Clean code
                        fixed_code = response.content
                        if "```python" in fixed_code:
                            fixed_code = fixed_code.split("```python", 1)[1].split("```", 1)[0].strip()
                        elif "```" in fixed_code:
                            fixed_code = fixed_code.split("```", 1)[1].split("```", 1)[0].strip()
                        
                        code = fixed_code
                        await asyncio.to_thread(write_file, base_folder, filename, code)
                        print(f"[Fixer] Applied fix, retrying...")
                        
                    except Exception as e:
                        print(f"[Fixer] Fix generation failed: {e}")
                        return {
                            "status": "error",
                            "error": f"Fix generation failed: {str(e)}",
                            "agent": self.name,
                            "filename": filename
                        }
            
            # All attempts failed
            final_code = await asyncio.to_thread(read_file, base_folder, filename)
            print(f"[Fixer] ⚠️ All attempts failed for {filename}")
            
            return {
                "status": "failed",
                "filename": filename,
                "message": f"Failed after {self.max_attempts} attempts",
                "last_error": error,
                "code": final_code,
                "agent": self.name
            }
            
        except Exception as e:
            print(f"[Fixer] Exception in execute: {e}")
            return {
                "status": "error",
                "error": f"Execution failed: {str(e)}",
                "agent": self.name,
                "filename": filename
            }
