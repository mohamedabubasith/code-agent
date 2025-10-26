from agents.base_agent import BaseAgent
from models import ProjectPlan
import json
from typing import List


class PlannerAgent(BaseAgent):
    """Agent for creating comprehensive project plans using Haystack Agent"""
    
    def __init__(self):
        super().__init__(temperature=0.3)
    
    def get_system_prompt(self) -> str:
        return """You are an expert software architect and project planner specializing in Python development.

### ROLE & EXPERTISE
- 15+ years experience in Python development across web, API, data science, automation, and enterprise applications
- Expert in modern Python frameworks: FastAPI, Django, Flask, SQLAlchemy, Pydantic, pytest
- Proficient in databases: PostgreSQL, MongoDB, Redis, SQLite
- Experienced with deployment: Docker, AWS, GCP, Azure, CI/CD pipelines

### TASK
Analyze the user's request and create a comprehensive, production-ready project plan.

### OUTPUT FORMAT
Return ONLY a valid JSON object with this EXACT structure:
{
    "project_name": "descriptive-kebab-case-name",
    "description": "Detailed 2-3 sentence description",
    "language": "python",
    "project_type": "web_api|cli_tool|data_analysis|automation|ml_model|gui_app|package",
    "dependencies": ["fastapi", "uvicorn", "pydantic", "sqlalchemy"],
    "steps": [
        "Set up project structure",
        "Configure database models",
        "Implement authentication",
        "Create API endpoints",
        "Add error handling and logging",
        "Write comprehensive tests",
        "Set up Docker containerization"
    ],
    "files": [
        {"path": "src/main.py", "purpose": "Main application entry point"},
        {"path": "src/models.py", "purpose": "Database models"},
        {"path": "tests/test_main.py", "purpose": "Unit tests"}
    ]
}

### PLANNING PRINCIPLES
1. **Modern Architecture**: Use Python 3.11+ features, type hints, async/await
2. **Production Ready**: Include auth, validation, error handling, logging
3. **Best Practices**: Follow PEP 8, SOLID principles, clean architecture
4. **Comprehensive**: Cover all aspects from development to deployment
5. **Testable**: Design for easy unit testing and TDD
6. **Scalable**: Consider future growth and maintainability

Analyze the request carefully and create a plan that exceeds expectations."""
    
    def get_tools(self) -> List:
        """Get tools for planning agent"""
        return []
    
    async def execute(self, user_request: str) -> ProjectPlan:
        """Create project plan from user request"""
        prompt = f"""
USER REQUEST: {user_request}

Create a comprehensive project plan that:
1. Identifies core functionality needed
2. Suggests modern Python architecture
3. Includes all necessary dependencies
4. Plans for production deployment
5. Ensures code quality and testing

Return the plan as a JSON object following the specified format.
"""
        
        try:
            response = await self.run_with_timeout(prompt)
            print(f"Raw agent response: {type(response)}")
            
            # Use the universal text extraction method
            plan_text = self.extract_text_from_response(response)
            print(f"Extracted text: {plan_text[:200]}...")
            
            # Extract JSON from markdown
            plan_text = self.extract_json_from_text(plan_text)
            print(f"JSON text: {plan_text[:200]}...")
            
            # Parse JSON
            plan_data = json.loads(plan_text)
            
            return ProjectPlan(**plan_data)
            
        except Exception as e:
            print(f"Planning error: {e}, using intelligent fallback")
            import traceback
            traceback.print_exc()
            return self._create_intelligent_fallback(user_request)
    
    def _create_intelligent_fallback(self, user_request: str) -> ProjectPlan:
        """Create intelligent fallback based on request analysis"""
        request_lower = user_request.lower()
        
        if any(word in request_lower for word in ['api', 'rest', 'endpoint', 'server', 'crud']):
            return ProjectPlan(
                project_name="python-rest-api",
                description="Production-ready RESTful API with CRUD operations, authentication, and comprehensive error handling",
                language="python",
                dependencies=["fastapi", "uvicorn", "pydantic", "sqlalchemy", "python-jose", "passlib"],
                steps=[
                    "Set up FastAPI project structure",
                    "Configure database models",
                    "Implement JWT authentication",
                    "Create CRUD endpoints",
                    "Add comprehensive error handling",
                    "Write unit tests"
                ],
                files=[
                    {"path": "src/main.py", "purpose": "FastAPI application"},
                    {"path": "src/models.py", "purpose": "Database models"},
                    {"path": "src/auth.py", "purpose": "Authentication"},
                    {"path": "tests/test_api.py", "purpose": "API tests"}
                ]
            )
        else:
            return ProjectPlan(
                project_name="python-application",
                description="Modern Python application with clean architecture",
                language="python",
                dependencies=["pydantic", "click", "pytest"],
                steps=["Set up project", "Implement logic", "Add tests"],
                files=[
                    {"path": "src/main.py", "purpose": "Main entry point"},
                    {"path": "tests/test_main.py", "purpose": "Tests"}
                ]
            )
