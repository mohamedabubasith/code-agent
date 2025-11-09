import os
import subprocess
from src.config import settings
from typing import Dict, Any

BASE_FOLDER = settings.GENERATED_PROJECTS_FOLDER

def run_python_code(filename: str) -> Dict[str, Any]:
    """Run a python file and capture output/errors"""
    path = os.path.join(BASE_FOLDER, filename)
    
    if not os.path.exists(path):
        return {
            "success": False,
            "output": "",
            "error": f"File {filename} does not exist."
        }
    
    try:
        result = subprocess.run(
            ["python", path],
            capture_output=True,
            text=True,
            timeout=settings.CODE_EXECUTION_TIMEOUT
        )
        
        if result.returncode == 0:
            return {
                "success": True,
                "output": result.stdout if result.stdout else "Program ran with no output.",
                "error": ""
            }
        else:
            return {
                "success": False,
                "output": result.stdout,
                "error": result.stderr
            }
    except subprocess.TimeoutExpired:
        return {
            "success": False,
            "output": "",
            "error": f"Execution timed out after {settings.CODE_EXECUTION_TIMEOUT} seconds"
        }
    except Exception as e:
        return {
            "success": False,
            "output": "",
            "error": str(e)
        }
