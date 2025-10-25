from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime


class FileVersionModel(BaseModel):
    """Model for file version tracking"""
    version_number: int
    content: str
    timestamp: datetime
    change_reason: str
    error: Optional[str] = None


class FileContextModel(BaseModel):
    """Model for file context"""
    file_path: str
    current_content: str
    versions: List[FileVersionModel] = Field(default_factory=list)
    dependencies: List[str] = Field(default_factory=list)
    dependents: List[str] = Field(default_factory=list)
    last_error: Optional[str] = None
    error_count: int = 0


class ConversationEntry(BaseModel):
    """Model for conversation history entry"""
    role: str  # "user" or "agent"
    message: str
    timestamp: datetime = Field(default_factory=datetime.now)


class ProjectContextModel(BaseModel):
    """Complete project context model"""
    project_path: str
    project_summary: str
    files: Dict[str, FileContextModel] = Field(default_factory=dict)
    conversation_history: List[ConversationEntry] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.now)
    last_updated: datetime = Field(default_factory=datetime.now)
    
    def to_summary(self) -> Dict[str, Any]:
        """Get summary of project context"""
        return {
            "project_path": self.project_path,
            "total_files": len(self.files),
            "total_conversations": len(self.conversation_history),
            "total_errors": sum(f.error_count for f in self.files.values()),
            "created_at": self.created_at.isoformat(),
            "last_updated": self.last_updated.isoformat()
        }


class DependencyGraph(BaseModel):
    """Model for tracking dependencies between files"""
    nodes: List[str] = Field(default_factory=list)  # File paths
    edges: List[tuple] = Field(default_factory=list)  # (from_file, to_file)
    
    def add_dependency(self, from_file: str, to_file: str):
        """Add a dependency edge"""
        if from_file not in self.nodes:
            self.nodes.append(from_file)
        if to_file not in self.nodes:
            self.nodes.append(to_file)
        
        edge = (from_file, to_file)
        if edge not in self.edges:
            self.edges.append(edge)
    
    def get_dependencies(self, file_path: str) -> List[str]:
        """Get all files that this file depends on"""
        return [to_file for from_file, to_file in self.edges if from_file == file_path]
    
    def get_dependents(self, file_path: str) -> List[str]:
        """Get all files that depend on this file"""
        return [from_file for from_file, to_file in self.edges if to_file == file_path]


class ChangeRecord(BaseModel):
    """Record of a change made to the project"""
    timestamp: datetime = Field(default_factory=datetime.now)
    file_path: str
    change_type: str  # "created", "modified", "deleted"
    description: str
    triggered_by: str  # "milestone", "error_fix", "user_request"
    milestone_id: Optional[int] = None
