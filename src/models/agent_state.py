from typing import Optional, Dict, List
from datetime import datetime
from .task_models import ExecutionPlan, Milestone, TaskStatus
from ..core.logging_config import get_logger

logger = get_logger(__name__)


class AgentState:
    """
    Manages the state of the agent throughout execution
    Tracks current progress, milestones, and execution history
    """
    
    def __init__(self):
        self.plan: Optional[ExecutionPlan] = None
        self.current_milestone_id: Optional[int] = None
        self.retry_count: Dict[int, int] = {}
        self.execution_log: List[Dict[str, any]] = []
        self.output_directory: str = ""
        self.start_time: Optional[datetime] = None
        self.end_time: Optional[datetime] = None
        self.status: str = "initialized"
        
        logger.info("Agent state initialized")
    
    def set_plan(self, plan: ExecutionPlan):
        """Set the execution plan"""
        self.plan = plan
        self.start_time = datetime.now()
        self.status = "planning_complete"
        logger.info(f"Plan set: {plan.project_name} with {len(plan.milestones)} milestones")
    
    def log(self, message: str, level: str = "info"):
        """Add log entry"""
        entry = {
            "timestamp": datetime.now(),
            "message": message,
            "level": level
        }
        self.execution_log.append(entry)
        
        if level == "error":
            logger.error(message)
        elif level == "warning":
            logger.warning(message)
        else:
            logger.info(message)
    
    def update_milestone_status(self, milestone_id: int, status: TaskStatus):
        """Update milestone status"""
        if not self.plan:
            return
        
        milestone = self.plan.get_milestone_by_id(milestone_id)
        if milestone:
            if status == TaskStatus.IN_PROGRESS:
                milestone.mark_in_progress()
                self.current_milestone_id = milestone_id
            elif status == TaskStatus.COMPLETED:
                milestone.mark_completed(milestone.generated_code or "")
            elif status == TaskStatus.FAILED:
                milestone.mark_failed(milestone.error or "Unknown error")
            
            self.log(f"Milestone {milestone_id} status: {status.value}")
    
    def increment_retry(self, milestone_id: int) -> int:
        """Increment retry count for a milestone"""
        if milestone_id not in self.retry_count:
            self.retry_count[milestone_id] = 0
        
        self.retry_count[milestone_id] += 1
        count = self.retry_count[milestone_id]
        
        self.log(f"Milestone {milestone_id} retry attempt {count}", "warning")
        return count
    
    def get_retry_count(self, milestone_id: int) -> int:
        """Get retry count for a milestone"""
        return self.retry_count.get(milestone_id, 0)
    
    def get_next_milestone(self) -> Optional[Milestone]:
        """Get next pending milestone with dependencies met"""
        if not self.plan:
            return None
        
        return self.plan.get_next_milestone()
    
    def get_progress(self) -> Dict[str, any]:
        """Get current progress statistics"""
        if not self.plan:
            return {
                "total": 0,
                "completed": 0,
                "failed": 0,
                "pending": 0,
                "in_progress": 0,
                "completion_rate": 0.0
            }
        
        return self.plan.get_progress()
    
    def is_complete(self) -> bool:
        """Check if all milestones are completed or failed"""
        if not self.plan:
            return False
        
        return self.plan.is_complete()
    
    def get_duration(self) -> float:
        """Get execution duration in seconds"""
        if not self.start_time:
            return 0.0
        
        end = self.end_time or datetime.now()
        return (end - self.start_time).total_seconds()
    
    def mark_complete(self):
        """Mark execution as complete"""
        self.end_time = datetime.now()
        self.status = "completed"
        self.log("Execution completed")
    
    def mark_failed(self, error: str):
        """Mark execution as failed"""
        self.end_time = datetime.now()
        self.status = "failed"
        self.log(f"Execution failed: {error}", "error")
    
    def get_summary(self) -> Dict[str, any]:
        """Get execution summary"""
        progress = self.get_progress()
        
        return {
            "status": self.status,
            "project_name": self.plan.project_name if self.plan else "unknown",
            "output_directory": self.output_directory,
            "duration_seconds": self.get_duration(),
            "progress": progress,
            "total_logs": len(self.execution_log),
            "total_retries": sum(self.retry_count.values())
        }
