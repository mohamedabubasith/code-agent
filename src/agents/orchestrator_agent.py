import os
import asyncio
from typing import Optional
from datetime import datetime

from src.services.llm_service import LLMService
from src.services.file_service import FileService
from src.services.execution_service import ExecutionService
from src.services.context_service import ContextService
from src.agents.planner_agent import PlannerAgent
from src.agents.code_generator_agent import CodeGeneratorAgent
from src.agents.error_analyzer_agent import ErrorAnalyzerAgent
from src.websocket.connection_manager import ConnectionManager
from src.models.task_models import TaskRequest, TaskStatus, TaskResult
from src.models.websocket_events import WSEventType
from src.core.config import get_settings
from src.core.exceptions import (
    TaskCancelledException, PlanningError, 
    CodeGenerationError, CodeExecutionError
)
from ..core.logging_config import get_logger

logger = get_logger(__name__)


class OrchestratorAgent:
    """
    Main orchestrator that coordinates all agents
    Manages the complete workflow from planning to execution
    """
    
    def __init__(
        self, 
        session_id: str,
        connection_manager: ConnectionManager
    ):
        self.session_id = session_id
        self.ws_manager = connection_manager
        self.settings = get_settings()
        
        # Initialize services
        self.llm_service = LLMService()
        self.file_service = FileService()
        self.execution_service = ExecutionService()
        
        # Context will be initialized when project is created
        self.context_service: Optional[ContextService] = None
        
        # Initialize agents
        self.planner_agent = PlannerAgent(self.llm_service)
        
        # These will be initialized after context is created
        self.code_generator_agent: Optional[CodeGeneratorAgent] = None
        self.error_analyzer_agent = ErrorAnalyzerAgent(self.llm_service)
        
        # Task state
        self.project_path: Optional[str] = None
        self.is_running = False
        self.start_time: Optional[datetime] = None
        
        logger.info(f"Orchestrator initialized for session: {session_id}")
    
    async def emit(
        self, 
        event_type: WSEventType, 
        message: str,
        data: Optional[dict] = None
    ):
        """Emit event to WebSocket"""
        await self.ws_manager.emit_event(
            self.session_id,
            event_type,
            message,
            data
        )
        logger.info(f"[{event_type.value}] {message}")
    
    def check_cancellation(self) -> bool:
        """Check if task was cancelled"""
        if self.ws_manager.is_cancelled(self.session_id):
            logger.warning(f"Task cancelled: {self.session_id}")
            return True
        return False
    
    async def execute_task(self, task: TaskRequest) -> TaskResult:
        """
        Execute complete coding task with real-time updates
        
        Args:
            task: Task request from user
            
        Returns:
            TaskResult with execution details
        """
        self.is_running = True
        self.start_time = datetime.now()
        self.ws_manager.set_task_status(self.session_id, "running")
        
        try:
            # Validate task
            if not task.validate_description():
                raise ValueError("Task description is too short or empty")
            
            # Task received
            await self.emit(
                WSEventType.TASK_RECEIVED,
                f"Task received: {task.description[:100]}...",
                {"description": task.description, "language": task.language}
            )
            
            # Phase 1: Planning
            plan = await self._planning_phase(task)
            
            if self.check_cancellation():
                raise TaskCancelledException("Task cancelled during planning")
            print("Planning completed. Project name:", plan)
            # Phase 2: Setup
            await self._setup_phase(plan)
            print("Project setup completed at", self.project_path)  
            
            if self.check_cancellation():
                raise TaskCancelledException("Task cancelled during setup")
            
            # Phase 3: Execution
            await self._execution_phase(plan)
            
            if self.check_cancellation():
                raise TaskCancelledException("Task cancelled during execution")
            
            # Phase 4: Completion
            result = await self._completion_phase(plan)
            
            return result
            
        except TaskCancelledException as e:
            await self.emit(
                WSEventType.TASK_FAILED,
                f"Task cancelled: {str(e)}",
                {"reason": "cancelled"}
            )
            return self._create_failure_result(plan, str(e))
            
        except Exception as e:
            logger.error(f"Task execution failed: {str(e)}", exc_info=True)
            await self.emit(
                WSEventType.ERROR,
                f"Fatal error: {str(e)}",
                {"error": str(e), "type": type(e).__name__}
            )
            return self._create_failure_result(plan if 'plan' in locals() else None, str(e))
            
        finally:
            self.is_running = False
            self.ws_manager.set_task_status(self.session_id, "completed")
    
    async def _planning_phase(self, task: TaskRequest):
        """Phase 1: Create execution plan"""
        await self.emit(
            WSEventType.PLANNING,
            "🧠 Analyzing requirements and creating execution plan...",
            {"status": "planning"}
        )
        
        try:
            plan = self.planner_agent.execute(task.description, task.language)
            
            await self.emit(
                WSEventType.PLAN_COMPLETE,
                f"✅ Plan created: {len(plan.milestones)} milestones",
                {
                    "project_name": plan.project_name,
                    "description": plan.description,
                    "total_milestones": len(plan.milestones),
                    "milestones": [
                        {
                            "id": m.id,
                            "description": m.description,
                            "file_path": m.file_path,
                            "dependencies": m.dependencies
                        }
                        for m in plan.milestones
                    ],
                    "folder_structure": plan.folder_structure
                }
            )
            
            await asyncio.sleep(0.5)  # Brief pause for UI
            return plan
            
        except PlanningError as e:
            logger.error(f"Planning failed: {str(e)}")
            raise
    
    async def _setup_phase(self, plan):
        """Phase 2: Setup project structure"""
        await self.emit(
            WSEventType.FILE_CREATED,
            "📁 Creating project structure...",
            {"project_name": plan.project_name}
        )
        
        # Create project structure
        self.project_path = self.file_service.create_project_structure(
            plan.project_name,
            plan.folder_structure
        )
        
        # Initialize context service
        self.context_service = ContextService(self.project_path)
        self.context_service.project_summary = plan.description
        
        # Initialize code generator with context
        self.code_generator_agent = CodeGeneratorAgent(
            self.llm_service,
            self.context_service
        )
        
        await self.emit(
            WSEventType.FILE_CREATED,
            f"✅ Project structure created",
            {
                "project_path": self.project_path,
                "folders": list(plan.folder_structure.keys())
            }
        )
        
        await asyncio.sleep(0.3)
    
    async def _execution_phase(self, plan):
        """Phase 3: Execute all milestones"""
        while True:
            if self.check_cancellation():
                return
            
            # Get next milestone
            milestone = plan.get_next_milestone()
            if not milestone:
                break
            
            # Execute milestone
            await self._execute_milestone(milestone, plan)
            
            # Progress update
            progress = plan.get_progress()
            await self.emit(
                WSEventType.PROGRESS_UPDATE,
                f"Progress: {progress['completed']}/{progress['total']} milestones",
                progress
            )
            
            await asyncio.sleep(0.3)
    
    async def _execute_milestone(self, milestone, plan):
        """Execute single milestone with retry logic"""
        # Milestone start
        milestone.mark_in_progress()
        await self.emit(
            WSEventType.MILESTONE_START,
            f"📍 Milestone {milestone.id}: {milestone.description}",
            {
                "milestone_id": milestone.id,
                "description": milestone.description,
                "file_path": milestone.file_path
            }
        )
        
        max_retries = self.settings.MAX_RETRIES
        previous_error = None
        
        for attempt in range(max_retries + 1):
            if self.check_cancellation():
                return
            
            try:
                # Generate code
                await self.emit(
                    WSEventType.CODE_GENERATION_START,
                    f"⚙️ Generating code (attempt {attempt + 1}/{max_retries + 1})",
                    {
                        "file_path": milestone.file_path,
                        "attempt": attempt + 1,
                        "is_retry": attempt > 0
                    }
                )
                
                # Show reasoning for retries
                if attempt > 0 and previous_error:
                    await self.emit(
                        WSEventType.REASONING_START,
                        "💭 Analyzing previous error and planning fix...",
                        {"error_summary": previous_error[:200]}
                    )
                
                print("Generating code... milestone:", milestone)
                # Generate code
                code = self.code_generator_agent.execute(
                    milestone,
                    is_fix=(attempt > 0),
                    previous_error=previous_error
                )
                print("Code generated: ", code[:100], "...")

                
                await self.emit(
                    WSEventType.CODE_GENERATION_COMPLETE,
                    f"✅ Code generated ({len(code.splitlines())} lines)",
                    {
                        "file_path": milestone.file_path,
                        "lines": len(code.splitlines()),
                        "size": len(code)
                    }
                )
                
                # Write file
                file_path = os.path.join(self.project_path, milestone.file_path)
                self.file_service.write_file(file_path, code)
                
                await self.emit(
                    WSEventType.FILE_WRITTEN,
                    f"💾 Saved: {milestone.file_path}",
                    {"file_path": milestone.file_path}
                )
                
                # Update context
                self.context_service.update_file(
                    file_path,
                    code,
                    f"Milestone {milestone.id}: {milestone.description}",
                    previous_error
                )
                
                # Validate syntax
                valid, message = self.execution_service.validate_syntax(code)
                if not valid:
                    raise CodeExecutionError(f"Syntax error: {message}")
                
                # Execute if main file
                if self._should_execute_file(milestone.file_path):
                    success = await self._execute_code(file_path, milestone)
                    if not success:
                        previous_error = self.context_service.files[
                            milestone.file_path
                        ].last_error
                        
                        if attempt < max_retries:
                            await self.emit(
                                WSEventType.RETRY_ATTEMPT,
                                f"🔄 Retrying with fix ({attempt + 1}/{max_retries})...",
                                {"attempt": attempt + 1}
                            )
                            await asyncio.sleep(1)
                        continue
                
                # Success!
                milestone.mark_completed(code)
                await self.emit(
                    WSEventType.MILESTONE_COMPLETE,
                    f"✅ Milestone {milestone.id} completed",
                    {"milestone_id": milestone.id}
                )
                return
                
            except Exception as e:
                previous_error = str(e)
                
                await self.emit(
                    WSEventType.ERROR_DETECTED,
                    f"❌ Error: {str(e)[:100]}",
                    {
                        "error": str(e),
                        "attempt": attempt + 1,
                        "will_retry": attempt < max_retries
                    }
                )
                
                if attempt < max_retries:
                    # Error analysis
                    await self.emit(
                        WSEventType.ERROR_ANALYSIS_START,
                        "🔍 AI analyzing error...",
                        {}
                    )
                    
                    fix_suggestion = self.error_analyzer_agent.execute(
                        code if 'code' in locals() else "",
                        str(e),
                        milestone.file_path
                    )
                    
                    await self.emit(
                        WSEventType.ERROR_ANALYSIS_COMPLETE,
                        "💡 Fix suggestion ready",
                        {"suggestion": fix_suggestion[:300]}
                    )
                    
                    previous_error = f"{str(e)}\n\nFix suggestion:\n{fix_suggestion}"
                    await asyncio.sleep(1)
        
        # Failed after all retries
        milestone.mark_failed(previous_error)
        await self.emit(
            WSEventType.MILESTONE_FAILED,
            f"❌ Milestone {milestone.id} failed after {max_retries} attempts",
            {"milestone_id": milestone.id, "error": previous_error}
        )
    
    async def _execute_code(self, file_path: str, milestone) -> bool:
        """Execute code and handle results"""
        await self.emit(
            WSEventType.CODE_EXECUTION_START,
            f"▶️ Executing {milestone.file_path}...",
            {"file_path": milestone.file_path}
        )
        
        start_time = datetime.now()
        success, output = self.execution_service.run_python_file(file_path)
        duration_ms = int((datetime.now() - start_time).total_seconds() * 1000)
        
        if success:
            await self.emit(
                WSEventType.CODE_EXECUTION_SUCCESS,
                f"✅ Executed successfully ({duration_ms}ms)",
                {
                    "output": output[:500] if output else "No output",
                    "duration_ms": duration_ms
                }
            )
            return True
        else:
            await self.emit(
                WSEventType.CODE_EXECUTION_ERROR,
                "❌ Execution failed",
                {
                    "error": output[:500],
                    "duration_ms": duration_ms
                }
            )
            return False
    
    def _should_execute_file(self, file_path: str) -> bool:
        """Determine if file should be executed"""
        return (
            file_path.endswith('.py') and
            ('main' in file_path.lower() or 'app' in file_path.lower())
        )
    
    async def _completion_phase(self, plan) -> TaskResult:
        """Phase 4: Complete and return results"""
        duration = (datetime.now() - self.start_time).total_seconds()
        progress = plan.get_progress()
        
        success = progress['failed'] == 0 and progress['completed'] == progress['total']
        
        if success:
            await self.emit(
                WSEventType.PROJECT_COMPLETE,
                f"🎉 Project completed successfully!",
                {
                    "project_path": self.project_path,
                    "duration_seconds": duration,
                    "completed_milestones": progress['completed'],
                    "total_milestones": progress['total']
                }
            )
        
        # Save context
        if self.context_service:
            context_file = os.path.join(self.project_path, ".agent_context.json")
            self.context_service.save_context(context_file)
        
        return TaskResult(
            success=success,
            project_name=plan.project_name,
            project_path=self.project_path,
            plan=plan,
            duration_seconds=duration,
            error=None if success else "Some milestones failed"
        )
    
    def _create_failure_result(self, plan, error: str) -> TaskResult:
        """Create failure result"""
        duration = (datetime.now() - self.start_time).total_seconds() if self.start_time else 0
        
        return TaskResult(
            success=False,
            project_name=plan.project_name if plan else "unknown",
            project_path=self.project_path or "",
            plan=plan,
            duration_seconds=duration,
            error=error
        )
