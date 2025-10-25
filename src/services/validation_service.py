import re
from typing import Dict, Any, List
from ..core.logging_config import get_logger

logger = get_logger(__name__)

class ValidationService:
    """
    Service for validating various inputs and outputs
    """
    
    def validate_task_request(self, description: str) -> bool:
        """Validate task request"""
        if not description or len(description.strip()) < 10:
            logger.warning("Task description too short")
            return False
        return True
    
    def validate_plan_structure(self, plan_data: Dict[str, Any]) -> bool:
        """Validate plan structure has required fields"""
        required_fields = ["project_name", "description", "milestones", "folder_structure"]
        
        for field in required_fields:
            if field not in plan_data:
                logger.warning(f"Plan missing required field: {field}")
                return False
        
        if not plan_data["milestones"]:
            logger.warning("Plan has no milestones")
            return False
        
        return True
    
    def validate_milestone(self, milestone: Dict[str, Any]) -> bool:
        """Validate milestone structure"""
        required_fields = ["id", "description"]
        
        for field in required_fields:
            if field not in milestone:
                logger.warning(f"Milestone missing field: {field}")
                return False
        
        return True
    def extract_code_from_response(self, response: str) -> str:
        """Extract code from LLM response (remove markdown fences)"""
        code = response.strip()
        
        # Try to extract code between markdown fences like ```python ... ```
        match = re.search(r"```(?:python)?\s*([\s\S]*?)\s*```", code, re.IGNORECASE)
        if match:
            code = match.group(1).strip()
        elif "```" in code:
            # Fallback: split on fences and take the middle section if present
            parts = code.split("```")
            if len(parts) >= 3:
                code = parts[1].strip()
            else:
                code = parts[-1].strip()
        else:
            code = code.strip()
        
        logger.info(f"Extracted code: {len(code)} chars")
        return code
