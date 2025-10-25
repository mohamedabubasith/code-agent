from typing import Optional
from .base_agent import BaseAgent
from ..services.llm_service import LLMService
from ..services.context_service import ContextService
from ..services.validation_service import ValidationService
from ..models.task_models import Milestone
from ..core.exceptions import CodeGenerationError

class CodeGeneratorAgent(BaseAgent):
    """
    Agent responsible for generating code
    Takes milestone specification and generates appropriate code
    """
    
    def __init__(
        self,
        llm_service: LLMService,
        context_service: ContextService
    ):
        super().__init__(llm_service)
        self.context_service = context_service
        self.validation_service = ValidationService()
        self.model = self.llm_service.get_model_for_task("generation")
    
    def execute(
        self,
        milestone: Milestone,
        is_fix: bool = False,
        previous_error: Optional[str] = None
    ) -> str:
        """
        Generate code for milestone
        
        Args:
            milestone: Milestone to generate code for
            is_fix: Whether this is fixing a previous error
            previous_error: Error message from previous attempt
            
        Returns:
            Generated code as string
            
        Raises:
            CodeGenerationError: If generation fails
        """
        self.log_start(f"Generating code for: {milestone.file_path}")
        
        try:
            # Build context
            file_context = ""
            project_context = ""
            
            if self.context_service.file_exists(milestone.file_path):
                file_context = self.context_service.get_file_context(
                    milestone.file_path,
                    include_dependencies=True
                )
            
            project_context = self.context_service.get_project_context(max_chars=4000)
            
            # Generate code
            code = self._generate_code(
                milestone,
                file_context,
                project_context,
                previous_error
            )
            
            # Extract code from markdown if needed
            code = self.validation_service.extract_code_from_response(code)
            
            if not code or len(code.strip()) < 10:
                raise CodeGenerationError("Generated code is empty or too short")
            
            # Auto-detect dependencies
            dependencies = self.context_service.analyze_dependencies_from_code(
                code,
                milestone.file_path
            )
            for dep in dependencies:
                self.context_service.add_dependency(milestone.file_path, dep)
            
            self.log_complete(f"Code generation ({len(code)} chars, {len(code.splitlines())} lines)")
            return code
            
        except CodeGenerationError:
            raise
        except Exception as e:
            self.log_error("Code generation", e)
            raise CodeGenerationError(f"Code generation failed: {str(e)}")
    
    def _generate_code(
        self,
        milestone: Milestone,
        file_context: str,
        project_context: str,
        previous_error: Optional[str]
    ) -> str:
        """Generate code using LLM with context"""
        
        system_prompt = """You are an expert programmer. Generate clean, production-ready code.

REQUIREMENTS:
- Write complete, working code (no placeholders or TODOs)
- Include proper error handling and validation
- Add clear docstrings and comments
- Follow language best practices and conventions
- Ensure code is immediately executable
- Use type hints (Python) or appropriate typing
- Handle edge cases gracefully
- Write defensive code that won't crash easily

IMPORTANT:
- Maintain consistency with existing project code
- Respect established patterns and architecture
- Use existing utilities and functions when available
- Don't duplicate functionality that already exists"""

        user_prompt = f"""Generate code for this milestone:

**Milestone Description:** {milestone.description}
**File Path:** {milestone.file_path}

=== PROJECT CONTEXT ===
{project_context}
"""

        if file_context:
            user_prompt += f"""

=== FILE CONTEXT ===
{file_context}
"""

        if previous_error:
            user_prompt += f"""

=== ⚠️ PREVIOUS ERROR (MUST FIX) ===
{previous_error[:800]}

CRITICAL: The code above had an error. Generate CORRECTED code that fixes this error.
Analyze the error carefully and ensure the fix addresses the root cause.
"""

        user_prompt += """

Generate ONLY the code, no explanations before or after.
If using Python, include all necessary imports at the top."""
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
        
        # Call NVIDIA API
        return self.llm_service.chat_completion(
            model=self.model,
            messages=messages,
            temperature=0.4 if not previous_error else 0.2,  # Lower temp for fixes
            max_tokens=8192
        )
