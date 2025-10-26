import subprocess
import os
from typing import Dict, List
import logging

logger = logging.getLogger(__name__)


class UVService:
    """Service for UV package manager operations"""
    
    @staticmethod
    def initialize_project(base_path: str, project_name: str, dependencies: List[str]) -> Dict:
        """Initialize UV project WITHOUT syncing to avoid affecting main project"""
        try:
            original_dir = os.getcwd()
            
            # Check if uv is installed
            check = subprocess.run(["uv", "--version"], capture_output=True, text=True)
            if check.returncode != 0:
                return {
                    "status": "warning",
                    "message": "UV not installed. Project created but dependencies not initialized."
                }
            
            os.chdir(base_path)
            
            # Initialize project (creates pyproject.toml)
            result = subprocess.run(
                ["uv", "init", "--name", project_name],
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode != 0:
                os.chdir(original_dir)
                return {
                    "status": "warning",
                    "message": f"UV init failed: {result.stderr}",
                    "instructions": f"Run 'cd {base_path} && uv sync' manually"
                }
            
            # DON'T run uv sync here - it affects the main project!
            # User should run it manually in the generated project
            
            os.chdir(original_dir)
            return {
                "status": "success",
                "message": "UV project initialized",
                "instructions": f"To install dependencies, run:\n  cd {base_path}\n  uv sync"
            }
            
        except Exception as e:
            os.chdir(original_dir)
            return {
                "status": "warning",
                "error": str(e),
                "instructions": f"Run 'cd {base_path} && uv sync' manually"
            }
    
    @staticmethod
    def execute_code(code: str, working_dir: str = None) -> Dict:
        """Execute Python code using the system Python, not UV"""
        try:
            result = subprocess.run(
                ["python", "-c", code],
                capture_output=True,
                text=True,
                timeout=10,
                cwd=working_dir
            )
            if result.returncode == 0:
                return {"status": "success", "output": result.stdout}
            else:
                return {"status": "error", "error": result.stderr}
        except subprocess.TimeoutExpired:
            return {"status": "error", "error": "Execution timeout"}
        except Exception as e:
            return {"status": "error", "error": str(e)}
