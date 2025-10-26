import ast
import json
from typing import Dict, Any, List
from models import FileStructure, ProjectPlan


class ValidationService:
    """Service for strict validation of generated content"""
    
    @staticmethod
    def validate_python_syntax(code: str) -> Dict[str, Any]:
        """Validate Python code syntax"""
        try:
            ast.parse(code)
            return {"valid": True, "error": None}
        except SyntaxError as e:
            return {
                "valid": False,
                "error": f"Syntax error at line {e.lineno}: {e.msg}"
            }
        except Exception as e:
            return {"valid": False, "error": str(e)}
    
    @staticmethod
    def validate_json_structure(json_str: str) -> Dict[str, Any]:
        """Validate JSON structure"""
        try:
            data = json.loads(json_str)
            return {"valid": True, "data": data, "error": None}
        except json.JSONDecodeError as e:
            return {"valid": False, "data": None, "error": str(e)}
    
    @staticmethod
    def validate_project_plan(plan: ProjectPlan) -> Dict[str, Any]:
        """Validate project plan completeness"""
        errors = []
        
        if not plan.project_name or len(plan.project_name) < 2:
            errors.append("Project name is too short")
        
        if not plan.description or len(plan.description) < 10:
            errors.append("Description is too brief")
        
        if not plan.steps or len(plan.steps) == 0:
            errors.append("No implementation steps defined")
        
        return {
            "valid": len(errors) == 0,
            "errors": errors
        }
    
    @staticmethod
    def validate_file_structure(files: List[FileStructure]) -> Dict[str, Any]:
        """Validate file structure completeness"""
        errors = []
        required_files = ["README.md", ".gitignore"]
        
        file_paths = [f.path for f in files]
        
        for required in required_files:
            if required not in file_paths:
                errors.append(f"Missing required file: {required}")
        
        # Check for at least one source file
        has_source = any(f.path.startswith("src/") for f in files)
        if not has_source:
            errors.append("No source files in src/ directory")
        
        # Validate Python files
        for file in files:
            if file.path.endswith(".py"):
                validation = ValidationService.validate_python_syntax(file.content)
                if not validation["valid"]:
                    errors.append(f"{file.path}: {validation['error']}")
        
        return {
            "valid": len(errors) == 0,
            "errors": errors
        }
