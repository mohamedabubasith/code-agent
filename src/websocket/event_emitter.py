from typing import Optional, Dict, Any
from ..models.websocket_events import WSEventType, WSMessage
from ..core.logging_config import get_logger

logger = get_logger(__name__)


class EventEmitter:
    """
    Utility class for emitting WebSocket events
    Provides convenient methods for common event types
    """
    
    def __init__(self, connection_manager, session_id: str):
        self.manager = connection_manager
        self.session_id = session_id
    
    async def emit(
        self, 
        event_type: WSEventType, 
        message: str,
        data: Optional[Dict[str, Any]] = None
    ):
        """Emit a generic event"""
        await self.manager.emit_event(
            self.session_id,
            event_type,
            message,
            data or {}
        )
    
    # Planning events
    async def planning_started(self, task_description: str):
        """Emit planning started event"""
        await self.emit(
            WSEventType.PLANNING,
            "🧠 Analyzing requirements and creating execution plan...",
            {"task_description": task_description[:200]}
        )
    
    async def plan_complete(self, plan_data: Dict[str, Any]):
        """Emit plan complete event"""
        await self.emit(
            WSEventType.PLAN_COMPLETE,
            f"✅ Plan created with {plan_data.get('total_milestones', 0)} milestones",
            plan_data
        )
    
    # Milestone events
    async def milestone_start(self, milestone_id: int, description: str, file_path: str):
        """Emit milestone start event"""
        await self.emit(
            WSEventType.MILESTONE_START,
            f"📍 Milestone {milestone_id}: {description}",
            {
                "milestone_id": milestone_id,
                "description": description,
                "file_path": file_path
            }
        )
    
    async def milestone_complete(self, milestone_id: int):
        """Emit milestone complete event"""
        await self.emit(
            WSEventType.MILESTONE_COMPLETE,
            f"✅ Milestone {milestone_id} completed",
            {"milestone_id": milestone_id}
        )
    
    async def milestone_failed(self, milestone_id: int, error: str):
        """Emit milestone failed event"""
        await self.emit(
            WSEventType.MILESTONE_FAILED,
            f"❌ Milestone {milestone_id} failed",
            {"milestone_id": milestone_id, "error": error[:500]}
        )
    
    # Code generation events
    async def code_generation_start(self, file_path: str, attempt: int, max_attempts: int):
        """Emit code generation start event"""
        await self.emit(
            WSEventType.CODE_GENERATION_START,
            f"⚙️ Generating code for {file_path} (attempt {attempt}/{max_attempts})",
            {
                "file_path": file_path,
                "attempt": attempt,
                "max_attempts": max_attempts
            }
        )
    
    async def code_generation_complete(self, file_path: str, lines: int):
        """Emit code generation complete event"""
        await self.emit(
            WSEventType.CODE_GENERATION_COMPLETE,
            f"✅ Code generated: {lines} lines",
            {"file_path": file_path, "lines": lines}
        )
    
    # File events
    async def file_created(self, file_path: str):
        """Emit file created event"""
        await self.emit(
            WSEventType.FILE_CREATED,
            f"📄 Created: {file_path}",
            {"file_path": file_path}
        )
    
    async def file_written(self, file_path: str, size: int):
        """Emit file written event"""
        await self.emit(
            WSEventType.FILE_WRITTEN,
            f"💾 Saved: {file_path} ({size} bytes)",
            {"file_path": file_path, "size": size}
        )
    
    # Execution events
    async def code_execution_start(self, file_path: str):
        """Emit code execution start event"""
        await self.emit(
            WSEventType.CODE_EXECUTION_START,
            f"▶️ Executing {file_path}...",
            {"file_path": file_path}
        )
    
    async def code_execution_success(self, output: str, duration_ms: int):
        """Emit code execution success event"""
        await self.emit(
            WSEventType.CODE_EXECUTION_SUCCESS,
            f"✅ Executed successfully ({duration_ms}ms)",
            {"output": output[:500], "duration_ms": duration_ms}
        )
    
    async def code_execution_error(self, error: str):
        """Emit code execution error event"""
        await self.emit(
            WSEventType.CODE_EXECUTION_ERROR,
            "❌ Execution failed",
            {"error": error[:500]}
        )
    
    # Error handling events
    async def error_detected(self, error: str, will_retry: bool):
        """Emit error detected event"""
        await self.emit(
            WSEventType.ERROR_DETECTED,
            f"❌ Error: {error[:100]}",
            {"error": error, "will_retry": will_retry}
        )
    
    async def error_analysis_start(self):
        """Emit error analysis start event"""
        await self.emit(
            WSEventType.ERROR_ANALYSIS_START,
            "🔍 AI analyzing error...",
            {}
        )
    
    async def error_analysis_complete(self, suggestion: str):
        """Emit error analysis complete event"""
        await self.emit(
            WSEventType.ERROR_ANALYSIS_COMPLETE,
            "💡 Fix suggestion ready",
            {"suggestion": suggestion[:300]}
        )
    
    async def retry_attempt(self, attempt: int, max_attempts: int):
        """Emit retry attempt event"""
        await self.emit(
            WSEventType.RETRY_ATTEMPT,
            f"🔄 Retrying ({attempt}/{max_attempts})...",
            {"attempt": attempt, "max_attempts": max_attempts}
        )
    
    # Reasoning events
    async def reasoning_start(self, context: str):
        """Emit reasoning start event"""
        await self.emit(
            WSEventType.REASONING_START,
            "💭 AI analyzing and planning...",
            {"context": context[:200]}
        )
    
    async def reasoning_complete(self):
        """Emit reasoning complete event"""
        await self.emit(
            WSEventType.REASONING_COMPLETE,
            "✅ Analysis complete",
            {}
        )
    
    # Progress events
    async def progress_update(self, completed: int, total: int, percentage: float):
        """Emit progress update event"""
        await self.emit(
            WSEventType.PROGRESS_UPDATE,
            f"Progress: {completed}/{total} milestones ({percentage:.1f}%)",
            {
                "completed": completed,
                "total": total,
                "percentage": percentage
            }
        )
    
    async def status_update(self, status: str, details: Optional[Dict[str, Any]] = None):
        """Emit status update event"""
        await self.emit(
            WSEventType.STATUS_UPDATE,
            f"Status: {status}",
            {"status": status, "details": details or {}}
        )
    
    # Completion events
    async def project_complete(self, project_path: str, duration: float):
        """Emit project complete event"""
        await self.emit(
            WSEventType.PROJECT_COMPLETE,
            "🎉 Project completed successfully!",
            {
                "project_path": project_path,
                "duration_seconds": duration
            }
        )
    
    async def task_failed(self, reason: str):
        """Emit task failed event"""
        await self.emit(
            WSEventType.TASK_FAILED,
            f"❌ Task failed: {reason}",
            {"reason": reason}
        )
