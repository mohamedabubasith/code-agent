from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any


class ProjectPlan(BaseModel):
    """Project planning response"""
    project_name: str = Field(..., description="Name of the project")
    description: str = Field(..., description="Project description")
    language: str = Field(default="python", description="Programming language")
    dependencies: List[str] = Field(default_factory=list, description="List of dependencies")
    steps: List[str] = Field(default_factory=list, description="Implementation steps")
    files: List[Dict[str, str]] = Field(default_factory=list, description="Files to create")


class FileStructure(BaseModel):
    """Individual file in project structure"""
    path: str = Field(..., description="File path relative to project root")
    content: str = Field(..., description="File content")


class RefinementRequest(BaseModel):
    """Request for code refinement"""
    target_file: Optional[str] = Field(None, description="Specific file to modify")
    modification_type: str = Field(..., description="Type of modification: add_feature, fix_bug, improve, refactor")
    description: str = Field(..., description="What to modify")
    context: Optional[str] = Field(None, description="Additional context")


class ConversationContext(BaseModel):
    """Conversation context for iterative refinement"""
    project_name: str
    current_files: List[FileStructure]
    conversation_history: List[Dict[str, str]] = Field(default_factory=list)
    iteration_count: int = 0


class WebSocketResponse(BaseModel):
    """WebSocket response message"""
    stage: str = Field(..., description="Current stage of operation")
    status: Optional[str] = Field(None, description="Status of current stage")
    message: Optional[str] = Field(None, description="Human-readable message")
    data: Optional[Dict[str, Any]] = Field(None, description="Additional data")
    socket_id: Optional[str] = Field(None, description="Unique socket identifier")
    iteration: Optional[int] = Field(None, description="Iteration number for loops")
    retry_count: Optional[int] = Field(None, description="Number of retries")
