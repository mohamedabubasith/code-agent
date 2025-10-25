from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from enum import Enum
from datetime import datetime

class TaskStatus(str, Enum):
    """Status of a task or milestone"""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"

class Milestone(BaseModel):
    """Represents a single milestone in the execution plan"""
    id: int
    description: str
    dependencies: List[int] = Field(default_factory=list)
    status: TaskStatus = TaskStatus.PENDING
    file_path: Optional[str] = None
    generated_code: Optional[str] = None
    error: Optional[str] = None
    retry_count: int = 0
    
    def mark_in_progress(self):
        """Mark milestone as in progress"""
        self.status = TaskStatus.IN_PROGRESS
    
    def mark_completed(self, code: str):
        """Mark milestone as completed"""
        self.status = TaskStatus.COMPLETED
        self.generated_code = code
        self.error = None
    
    def mark_failed(self, error: str):
        """Mark milestone as failed"""
        self.status = TaskStatus.FAILED
        self.error = error
    
    def increment_retry(self):
        """Increment retry counter"""
        self.retry_count += 1

class ExecutionPlan(BaseModel):
    """Complete execution plan with milestones"""
    project_name: str
    description: str
    folder_structure: Dict[str, List[str]]
    milestones: List[Milestone]
    created_at: datetime = Field(default_factory=datetime.now)
    
    def get_pending_milestones(self) -> List[Milestone]:
        """Get all pending milestones"""
        return [m for m in self.milestones if m.status == TaskStatus.PENDING]
    
    def get_completed_milestones(self) -> List[Milestone]:
        """Get all completed milestones"""
        return [m for m in self.milestones if m.status == TaskStatus.COMPLETED]
    
    def get_failed_milestones(self) -> List[Milestone]:
        """Get all failed milestones"""
        return [m for m in self.milestones if m.status == TaskStatus.FAILED]
    
    def get_milestone_by_id(self, milestone_id: int) -> Optional[Milestone]:
        """Get milestone by ID"""
        for milestone in self.milestones:
            if milestone.id == milestone_id:
                return milestone
        return None
    
    def get_next_milestone(self) -> Optional[Milestone]:
        """Get next milestone ready to execute (dependencies met)"""
        for milestone in self.milestones:
            if milestone.status == TaskStatus.PENDING:
                # Check if all dependencies are completed
                deps_met = all(
                    self.get_milestone_by_id(dep_id).status == TaskStatus.COMPLETED
                    for dep_id in milestone.dependencies
                    if self.get_milestone_by_id(dep_id) is not None
                )
                if deps_met:
                    return milestone
        return None
    
    def is_complete(self) -> bool:
        """Check if all milestones are completed or failed"""
        return all(
            m.status in [TaskStatus.COMPLETED, TaskStatus.FAILED]
            for m in self.milestones
        )
    
    def get_progress(self) -> Dict[str, Any]:
        """Get progress statistics"""
        total = len(self.milestones)
        completed = len(self.get_completed_milestones())
        failed = len(self.get_failed_milestones())
        pending = len(self.get_pending_milestones())
        in_progress = total - completed - failed - pending
        
        return {
            "total": total,
            "completed": completed,
            "failed": failed,
            "pending": pending,
            "in_progress": in_progress,
            "completion_rate": (completed / total * 100) if total > 0 else 0
        }

class TaskRequest(BaseModel):
    """User's coding task request"""
    description: str
    requirements: Optional[List[str]] = Field(default_factory=list)
    language: str = "python"
    framework: Optional[str] = None
    
    def validate_description(self) -> bool:
        """Validate task description is sufficient"""
        return len(self.description.strip()) >= 10

class TaskResult(BaseModel):
    """Result of task execution"""
    success: bool
    project_name: str
    project_path: str
    plan: ExecutionPlan
    duration_seconds: float
    error: Optional[str] = None
    
    def to_summary(self) -> Dict[str, Any]:
        """Get summary of task result"""
        progress = self.plan.get_progress()
        return {
            "success": self.success,
            "project_name": self.project_name,
            "project_path": self.project_path,
            "total_milestones": progress["total"],
            "completed_milestones": progress["completed"],
            "failed_milestones": progress["failed"],
            "completion_rate": progress["completion_rate"],
            "duration_seconds": self.duration_seconds,
            "error": self.error
        }
