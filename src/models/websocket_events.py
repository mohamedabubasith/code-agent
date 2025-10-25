from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List, Literal
from datetime import datetime
from enum import Enum


class WSEventType(str, Enum):
    """WebSocket event types"""
    # Connection events
    CONNECTED = "connected"
    DISCONNECTED = "disconnected"
    ERROR = "error"
    
    # Agent lifecycle events
    TASK_RECEIVED = "task_received"
    PLANNING = "planning"
    PLAN_COMPLETE = "plan_complete"
    
    # Milestone events
    MILESTONE_START = "milestone_start"
    MILESTONE_COMPLETE = "milestone_complete"
    MILESTONE_FAILED = "milestone_failed"
    
    # Code generation events
    CODE_GENERATION_START = "code_generation_start"
    CODE_GENERATION_COMPLETE = "code_generation_complete"
    
    # File operations
    FILE_CREATED = "file_created"
    FILE_WRITTEN = "file_written"
    
    # Execution events
    CODE_EXECUTION_START = "code_execution_start"
    CODE_EXECUTION_SUCCESS = "code_execution_success"
    CODE_EXECUTION_ERROR = "code_execution_error"
    
    # Error handling events
    ERROR_DETECTED = "error_detected"
    ERROR_ANALYSIS_START = "error_analysis_start"
    ERROR_ANALYSIS_COMPLETE = "error_analysis_complete"
    RETRY_ATTEMPT = "retry_attempt"
    
    # AI reasoning events
    REASONING_START = "reasoning_start"
    REASONING_COMPLETE = "reasoning_complete"
    
    # Completion
    PROJECT_COMPLETE = "project_complete"
    TASK_FAILED = "task_failed"
    
    # Progress updates
    PROGRESS_UPDATE = "progress_update"
    STATUS_UPDATE = "status_update"


class WSMessage(BaseModel):
    """Base WebSocket message structure"""
    event: WSEventType
    timestamp: datetime = Field(default_factory=datetime.now)
    message: str
    data: Optional[Dict[str, Any]] = None
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
    
    def to_json(self) -> str:
        """Convert to JSON string for sending"""
        return self.model_dump_json()


# Client -> Server messages
class ClientMessage(BaseModel):
    """Messages from client to server"""
    action: Literal["start_task", "cancel", "pause", "resume", "get_status"]
    data: Optional[Dict[str, Any]] = None
