from .base_agent import BaseAgent
from ..services.llm_service import LLMService
from ..core.exceptions import CodeExecutionError

class ErrorAnalyzerAgent(BaseAgent):
    """
    Agent responsible for analyzing errors and providing fix suggestions
    Uses reasoning models to deeply understand errors
    """
    
    def __init__(self, llm_service: LLMService):
        super().__init__(llm_service)
        self.model = self.llm_service.get_model_for_task("correction")
    
    def execute(self, code: str, error: str, file_path: str) -> str:
        """
        Analyze error and provide detailed fix instructions
        
        Args:
            code: Code that caused the error
            error: Error message/traceback
            file_path: Path to file with error
            
        Returns:
            Detailed fix instructions
        """
        self.log_start(f"Analyzing error in: {file_path}")
        
        try:
            fix_instructions = self._analyze_error(code, error, file_path)
            
            self.log_complete("Error analysis")
            return fix_instructions
            
        except Exception as e:
            self.log_error("Error analysis", e)
            return f"Error analysis failed: {str(e)}. Original error: {error[:200]}"
    
    def _analyze_error(self, code: str, error: str, file_path: str) -> str:
        """Analyze error using reasoning model"""
        
        system_prompt = """You are an expert debugger and software engineer. 

Your task is to analyze code errors deeply and provide actionable fix instructions.

Your analysis should include:
1. **Root Cause**: What exactly is causing the error?
2. **Why It Happened**: Explain the underlying reason
3. **Impact**: What parts of the code are affected?
4. **Fix Strategy**: Specific steps to fix the error
5. **Prevention**: How to avoid this error in the future

Be specific, actionable, and clear. Provide exact code changes when possible."""

        user_prompt = f"""Analyze this error:

**File:** {file_path}

**Code:**
{code}

**Error:**
{error}


Provide a detailed analysis and fix instructions."""
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
        
        # Use reasoning model (like DeepSeek-R1)
        return self.llm_service.chat_completion(
            model=self.model,
            messages=messages,
            temperature=0.2,  # Low temperature for precise analysis
            max_tokens=2048
        )
    
    def get_quick_fix_suggestion(self, error: str) -> str:
        """Get quick fix suggestion for common errors"""
        
        error_lower = error.lower()
        
        # Common error patterns
        if "modulenotfounderror" in error_lower or "no module named" in error_lower:
            return "Missing import. Add the required module import at the top of the file."
        
        elif "syntaxerror" in error_lower:
            return "Syntax error. Check for missing colons, parentheses, or indentation issues."
        
        elif "nameerror" in error_lower:
            return "Variable not defined. Ensure the variable is defined before use."
        
        elif "typeerror" in error_lower:
            return "Type mismatch. Check the types being passed to functions/operations."
        
        elif "indentationerror" in error_lower:
            return "Indentation error. Ensure consistent use of spaces or tabs."
        
        elif "keyerror" in error_lower:
            return "Dictionary key not found. Check key exists before accessing."
        
        elif "indexerror" in error_lower:
            return "List index out of range. Verify list length before accessing."
        
        elif "attributeerror" in error_lower:
            return "Attribute doesn't exist. Check object has the attribute before accessing."
        
        elif "valueerror" in error_lower:
            return "Invalid value. Validate input values before processing."
        
        elif "zerodivisionerror" in error_lower:
            return "Division by zero. Add check to prevent zero divisor."
        
        else:
            return "Error detected. Running full analysis..."
