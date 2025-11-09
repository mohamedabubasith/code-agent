import os
import subprocess
from src.config import settings
from typing import Dict, Any

def run_python_code(base_folder: str, filename: str) -> Dict[str, Any]:
    """Run a python file and capture output/errors"""
    path = os.path.join(base_folder, filename)
    
    print(f"[ExecutionTools] Running: {filename} in {base_folder}")
    
    if not os.path.exists(path):
        return {
            "success": False,
            "output": "",
            "error": f"File {filename} does not exist at {path}"
        }
    
    try:
        # Add environment variable to suppress pip warnings
        env = os.environ.copy()
        env['PYTHONWARNINGS'] = 'ignore'
        env['PIP_DISABLE_PIP_VERSION_CHECK'] = '1'
        
        result = subprocess.run(
            ["python", filename],
            capture_output=True,
            text=True,
            timeout=settings.CODE_EXECUTION_TIMEOUT,
            cwd=base_folder,
            env=env,  # Use modified environment
            creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if os.name == 'nt' else 0
        )
        
        # Filter out pip notices from stderr
        stderr = result.stderr
        if stderr:
            # Remove pip update notices
            lines = stderr.split('\n')
            filtered_lines = [
                line for line in lines 
                if not line.startswith('[notice]') 
                and 'new release of pip' not in line.lower()
                and 'To update, run:' not in line
            ]
            stderr = '\n'.join(filtered_lines).strip()
        
        if result.returncode == 0:
            return {
                "success": True,
                "output": result.stdout if result.stdout else "Program ran with no output.",
                "error": ""
            }
        else:
            # If stderr is empty after filtering, use stdout
            error_msg = stderr if stderr else result.stdout
            print(f"[ExecutionTools] Error (filtered): {error_msg}")
            
            return {
                "success": False,
                "output": result.stdout,
                "error": error_msg or "Unknown error - check Python syntax"
            }
    except subprocess.TimeoutExpired as e:
        return {
            "success": False,
            "output": e.stdout.decode() if e.stdout else "",
            "error": f"Execution timed out after {settings.CODE_EXECUTION_TIMEOUT} seconds."
        }
    except Exception as e:
        return {
            "success": False,
            "output": "",
            "error": f"Execution error: {str(e)}"
        }
