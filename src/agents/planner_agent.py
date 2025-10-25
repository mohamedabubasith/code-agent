import json
from typing import Dict, Any
from .base_agent import BaseAgent
from ..services.llm_service import LLMService
from ..services.validation_service import ValidationService
from ..models.task_models import ExecutionPlan, Milestone, TaskStatus
from ..core.exceptions import PlanningError


class PlannerAgent(BaseAgent):
    """
    Agent responsible for creating execution plans
    Takes task description and generates structured plan with milestones
    """
    
    def __init__(self, llm_service: LLMService):
        super().__init__(llm_service)
        self.validation_service = ValidationService()
        self.model = self.llm_service.get_model_for_task("planning")
    
    def execute(self, task_description: str, language: str = "python") -> ExecutionPlan:
        """
        Create execution plan for task
        
        Args:
            task_description: Description of coding task
            language: Programming language (default: python)
            
        Returns:
            ExecutionPlan object with milestones and folder structure
            
        Raises:
            PlanningError: If planning fails
        """
        self.log_start(f"Planning for: {task_description[:50]}...")
        
        try:
            # Generate plan using LLM
            plan_data = self._generate_plan(task_description, language)
            
            # Validate plan structure
            if not self.validation_service.validate_plan_structure(plan_data):
                raise PlanningError("Generated plan has invalid structure")
            
            # Convert to ExecutionPlan model
            plan = self._parse_plan(plan_data)
            
            # Validate milestones
            self._validate_milestones(plan)
            
            self.log_complete(f"Planning ({len(plan.milestones)} milestones)")
            return plan
            
        except PlanningError:
            raise
        except Exception as e:
            self.log_error("Planning", e)
            raise PlanningError(f"Planning failed: {str(e)}")
    
    def _generate_plan(self, task_description: str, language: str) -> Dict[str, Any]:
        """Generate plan using LLM"""
        
        system_prompt = f"""You are an expert software architect. Create a detailed execution plan.

Your response MUST be valid JSON with this EXACT structure:
{{
  "project_name": "descriptive_project_name",
  "description": "brief project description",
  "folder_structure": {{
    "root": ["src", "tests", "README.md"],
    "src": ["main.py", "utils.py"],
    "tests": ["test_main.py"]
  }},
  "milestones": [
    {{
      "id": 1,
      "description": "Create main.py with basic structure",
      "dependencies": [],
      "file_path": "src/main.py"
    }},
    {{
      "id": 2,
      "description": "Create utils.py with helper functions",
      "dependencies": [1],
      "file_path": "src/utils.py"
    }}
  ]
}}

CRITICAL RULES:
1. Break task into clear, sequential milestones
2. Each milestone creates ONE specific file
3. Include proper folder structure (src, tests, docs, etc.)
4. Specify dependencies by milestone ID (which milestones must complete first)
5. Use {language} as the programming language
6. Keep milestones atomic and testable
7. Use snake_case for Python files, appropriate naming for other languages
8. Start with milestone ID 1 and increment sequentially
9. file_path should be relative (e.g., "src/main.py")

Respond with ONLY the JSON, no markdown, no explanations."""

        user_prompt = f"""Create an execution plan for this coding task:

Task: {task_description}

Language: {language}

Respond with the JSON structure only."""
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
        
        # Call NVIDIA API
        response = self.llm_service.chat_completion(
            model=self.model,
            messages=messages,
            temperature=0.3,
            max_tokens=2048
        )

        print("PlannerAgent response:", response)
        
        # Parse JSON response
        return self._parse_json_response(response)
    
    def _parse_json_response(self, response: str) -> Dict[str, Any]:
        """Extract and parse JSON from LLM response"""
        try:
            # Clean up response
            response = response.strip()
            
            # Remove markdown code blocks if present
            if "```json" in response:
                # Extract content between ```json and the next ```
                start = response.find("```json") + len("```json")
                end = response.find("```", start)
                if end != -1:
                    response = response[start:end].strip()
                else:
                    response = response[start:].strip()
            elif "```" in response:
                # Extract content between the first ``` and the next ```
                start = response.find("```") + len("```")
                end = response.find("```", start)
                if end != -1:
                    response = response[start:end].strip()
                else:
                    response = response[start:].strip()
            
            # Parse JSON
            plan_data = json.loads(response)
            
            # Validate required fields exist
            required_fields = ["project_name", "description", "milestones", "folder_structure"]
            for field in required_fields:
                if field not in plan_data:
                    raise PlanningError(f"Missing required field: {field}")
            
            return plan_data
            
        except json.JSONDecodeError as e:
            self.logger.error(f"JSON parse error: {e}")
            self.logger.error(f"Response (first 500 chars): {response[:500]}")
            raise PlanningError(f"Failed to parse plan JSON: {e}")
        except KeyError as e:
            raise PlanningError(f"Invalid plan structure: missing {e}")
    
    def _parse_plan(self, plan_data: Dict[str, Any]) -> ExecutionPlan:
        """Convert plan data dict to ExecutionPlan model"""
        
        try:
            # Parse milestones
            milestones = []
            for m in plan_data['milestones']:
                milestone = Milestone(
                    id=int(m['id']),
                    description=str(m['description']),
                    dependencies=[int(dep) for dep in m.get('dependencies', [])],
                    status=TaskStatus.PENDING,
                    file_path=str(m.get('file_path', ''))
                )
                milestones.append(milestone)
            
            # Create ExecutionPlan
            plan = ExecutionPlan(
                project_name=str(plan_data['project_name']),
                description=str(plan_data['description']),
                folder_structure=dict(plan_data['folder_structure']),
                milestones=milestones
            )
            
            return plan
            
        except (KeyError, ValueError, TypeError) as e:
            self.logger.error(f"Error parsing plan data: {e}")
            raise PlanningError(f"Failed to parse plan data: {e}")
    
    def _validate_milestones(self, plan: ExecutionPlan):
        """Validate milestone structure and dependencies"""
        
        if not plan.milestones:
            raise PlanningError("Plan has no milestones")
        
        milestone_ids = {m.id for m in plan.milestones}
        
        # Check for duplicate IDs
        if len(milestone_ids) != len(plan.milestones):
            raise PlanningError("Duplicate milestone IDs found")
        
        # Validate dependencies exist
        for milestone in plan.milestones:
            for dep_id in milestone.dependencies:
                if dep_id not in milestone_ids:
                    raise PlanningError(
                        f"Milestone {milestone.id} has invalid dependency: {dep_id}"
                    )
            
            # Check file path exists
            if not milestone.file_path:
                self.logger.warning(f"Milestone {milestone.id} has no file_path")
        
        self.logger.info(f"Validated {len(plan.milestones)} milestones")
