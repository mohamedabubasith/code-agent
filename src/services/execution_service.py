import subprocess
from pathlib import Path
from typing import Tuple
from ..core.config import get_settings
from ..core.exceptions import CodeExecutionError
from ..core.logging_config import get_logger

logger = get_logger(__name__)

class ExecutionService:
    """
    Service for executing code safely
    Runs code in subprocess with timeout and captures output
    """
    
    def __init__(self):
        self.settings = get_settings()
        self.timeout = self.settings.CODE_TIMEOUT
    
    def validate_syntax(self, code: str) -> Tuple[bool, str]:
        """
        Validate Python syntax without execution
        
        Args:
            code: Python code to validate
            
        Returns:
            Tuple of (is_valid, message)
        """
        try:
            compile(code, '<string>', 'exec')
            logger.info("Syntax validation passed")
            return True, "Syntax valid"
        except SyntaxError as e:
            error_msg = f"Line {e.lineno}: {e.msg}"
            logger.warning(f"Syntax error: {error_msg}")
            return False, error_msg
    
    def run_python_file(self, file_path: str) -> Tuple[bool, str]:
        """
        Execute a Python file in subprocess
        
        Args:
            file_path: Path to Python file
            
        Returns:
            Tuple of (success, output/error)
        """
        try:
            logger.info(f"Executing Python file: {file_path}")
            
            result = subprocess.run(
                ['python', file_path],
                capture_output=True,
                text=True,
                timeout=self.timeout,
                cwd=str(Path(file_path).parent)
            )
            
            if result.returncode == 0:
                output = result.stdout if result.stdout else "Executed successfully (no output)"
                logger.info(f"Execution succeeded: {file_path}")
                return True, output
            else:
                error = result.stderr if result.stderr else "Unknown error"
                logger.warning(f"Execution failed: {file_path} - {error[:100]}")
                return False, error
                
        except subprocess.TimeoutExpired:
            error_msg = f"Execution timeout after {self.timeout}s"
            logger.error(error_msg)
            return False, error_msg
        
        except Exception as e:
            error_msg = f"Execution error: {str(e)}"
            logger.error(error_msg)
            return False, error_msg
