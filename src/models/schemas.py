from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from datetime import datetime

class AgentMessage(BaseModel):
    role: str
    content: str
    metadata: Optional[Dict[str, Any]] = None
    timestamp: Optional[float] = None

class FileInfo(BaseModel):
    filename: str
    purpose: str
    dependencies: List[str] = []

class ProjectPlan(BaseModel):
    project_name: str
    files: List[FileInfo]
    execution_order: List[str]
    estimated_complexity: str

class TaskResult(BaseModel):
    status: str
    agent: str
    data: Dict[str, Any]
    timestamp: float

class WebSocketMessage(BaseModel):
    type: str
    content: str
    timestamp: Optional[float] = None
