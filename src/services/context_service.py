from typing import Dict, List, Optional, Any
from pathlib import Path
from datetime import datetime
import json

from ..core.logging_config import get_logger
from ..core.exceptions import FileOperationError

logger = get_logger(__name__)


class FileVersion:
    """Represents a version of a file"""
    def __init__(self, content: str, timestamp: datetime, reason: str, error: Optional[str] = None):
        self.content = content
        self.timestamp = timestamp
        self.reason = reason
        self.error = error
        self.version_number = 1


class FileContext:
    """Context for a single file"""
    def __init__(self, file_path: str, initial_content: str = ""):
        self.file_path = file_path
        self.current_content = initial_content
        self.versions: List[FileVersion] = []
        self.dependencies: List[str] = []
        self.dependents: List[str] = []
        self.last_error: Optional[str] = None
        self.error_count: int = 0
    
    def add_version(self, content: str, reason: str, error: Optional[str] = None):
        """Add a new version"""
        version = FileVersion(content, datetime.now(), reason, error)
        version.version_number = len(self.versions) + 1
        self.versions.append(version)
        self.current_content = content
        
        if error:
            self.last_error = error
            self.error_count += 1


class ContextService:
    """
    Service for managing project context
    Tracks all files, their versions, dependencies, and changes
    """
    
    def __init__(self, project_path: str):
        self.project_path = Path(project_path)
        self.files: Dict[str, FileContext] = {}
        self.project_summary: str = ""
        self.conversation_history: List[Dict[str, Any]] = []
        
        logger.info(f"Context service initialized for: {project_path}")

    def file_exists(self, file_path: str) -> bool:
        """Check if file is tracked in context"""
        relative_path = self._get_relative_path(file_path)
        return relative_path in self.files
    
    def register_file(
        self, 
        file_path: str, 
        initial_content: str = "", 
        reason: str = "Initial creation"
    ):
        """Register a new file in context"""
        relative_path = self._get_relative_path(file_path)
        
        if relative_path not in self.files:
            self.files[relative_path] = FileContext(relative_path, initial_content)
            self.files[relative_path].add_version(initial_content, reason)
            logger.info(f"File registered: {relative_path}")
    
    def update_file(
        self, 
        file_path: str, 
        content: str, 
        reason: str, 
        error: Optional[str] = None
    ):
        """Update file content and track change"""
        relative_path = self._get_relative_path(file_path)
        
        if relative_path not in self.files:
            self.register_file(file_path, content, reason)
        else:
            self.files[relative_path].add_version(content, reason, error)
            logger.info(f"File updated: {relative_path} (v{len(self.files[relative_path].versions)})")
    
    def get_file_context(self, file_path: str, include_dependencies: bool = True) -> str:
        """Get comprehensive context for a file"""
        relative_path = self._get_relative_path(file_path)
        
        if relative_path not in self.files:
            return f"File not found in context: {relative_path}"
        
        file_ctx = self.files[relative_path]
        
        context_parts = [
            f"=== File: {relative_path} ===",
            f"Total versions: {len(file_ctx.versions)}",
            f"Error count: {file_ctx.error_count}",
        ]
        
        # Add last error if exists
        if file_ctx.last_error:
            context_parts.append(f"\n⚠️ Last Error:\n{file_ctx.last_error[:300]}")
        
        # Add recent changes (last 3 versions)
        if file_ctx.versions:
            context_parts.append("\n--- Recent Changes ---")
            for version in file_ctx.versions[-3:]:
                time_str = version.timestamp.strftime('%H:%M:%S')
                context_parts.append(f"v{version.version_number} ({time_str}): {version.reason}")
        
        # Current content
        context_parts.append(f"\n--- Current Content ---")
        context_parts.append(file_ctx.current_content)
        
        # Add dependency context
        if include_dependencies and file_ctx.dependencies:
            context_parts.append("\n--- Dependencies ---")
            for dep in file_ctx.dependencies[:3]:  # Limit to 3 deps
                if dep in self.files:
                    dep_content = self.files[dep].current_content
                    snippet = dep_content[:500] + "..." if len(dep_content) > 500 else dep_content
                    context_parts.append(f"\n{dep}:\n{snippet}")
        
        return "\n".join(context_parts)
    
    def get_project_context(self, max_chars: int = 6000) -> str:
        """Get overview of entire project"""
        context_parts = [
            f"=== PROJECT CONTEXT ===",
            f"Project: {self.project_path.name}",
            f"Total files: {len(self.files)}",
        ]
        
        if self.project_summary:
            context_parts.append(f"\nDescription: {self.project_summary}")
        
        context_parts.append("\n=== FILES ===")
        
        total_chars = sum(len(p) for p in context_parts)
        
        for file_path, file_ctx in self.files.items():
            if total_chars >= max_chars:
                context_parts.append("\n[Additional files truncated...]")
                break
            
            file_info = [
                f"\n📄 {file_path}:",
                f"  Purpose: {file_ctx.versions[-1].reason if file_ctx.versions else 'Unknown'}",
                f"  Lines: {len(file_ctx.current_content.splitlines())}",
                f"  Status: {'❌ Has errors' if file_ctx.last_error else '✅ Clean'}"
            ]
            
            # Add small snippet
            snippet = file_ctx.current_content[:200]
            file_info.append(f"  Preview: {snippet}...")
            
            file_summary = "\n".join(file_info)
            
            if total_chars + len(file_summary) < max_chars:
                context_parts.append(file_summary)
                total_chars += len(file_summary)
        
        return "\n".join(context_parts)
    
    def add_dependency(self, file_path: str, depends_on: str):
        """Track that one file depends on another"""
        file_rel = self._get_relative_path(file_path)
        depends_rel = self._get_relative_path(depends_on)
        
        if file_rel in self.files and depends_rel not in self.files[file_rel].dependencies:
            self.files[file_rel].dependencies.append(depends_rel)
        
        if depends_rel in self.files and file_rel not in self.files[depends_rel].dependents:
            self.files[depends_rel].dependents.append(file_rel)
        
        logger.info(f"Dependency: {file_rel} -> {depends_rel}")
    
    def analyze_dependencies_from_code(self, code: str, file_path: str) -> List[str]:
        """Automatically detect dependencies from code"""
        dependencies = []
        
        # Detect Python imports
        for line in code.splitlines():
            line = line.strip()
            
            # from . import or from src import
            if line.startswith('from ') and ('.' in line or 'src' in line):
                parts = line.split()
                if len(parts) >= 2:
                    module = parts[1].replace('.', '/').replace('src/', '')
                    
                    # Try to find matching tracked file
                    for tracked_file in self.files.keys():
                        if module in tracked_file:
                            dependencies.append(tracked_file)
        
        return dependencies
    
    def get_error_history(self) -> str:
        """Get history of all errors in project"""
        error_parts = ["=== ERROR HISTORY ==="]
        
        for file_path, file_ctx in self.files.items():
            if file_ctx.error_count > 0:
                error_parts.append(f"\n{file_path}: {file_ctx.error_count} error(s)")
                if file_ctx.last_error:
                    error_parts.append(f"  Last: {file_ctx.last_error[:150]}...")
        
        return "\n".join(error_parts) if len(error_parts) > 1 else "No errors recorded"
    
    def add_conversation(self, role: str, message: str):
        """Track conversation history"""
        self.conversation_history.append({
            "role": role,
            "message": message,
            "timestamp": datetime.now().isoformat()
        })
    
    def get_conversation_context(self, last_n: int = 5) -> str:
        """Get recent conversation history"""
        recent = self.conversation_history[-last_n:]
        
        context_parts = ["=== RECENT CONVERSATION ==="]
        for item in recent:
            time = datetime.fromisoformat(item["timestamp"]).strftime('%H:%M:%S')
            context_parts.append(f"[{time}] {item['role']}: {item['message'][:100]}")
        
        return "\n".join(context_parts)
    
    def save_context(self, output_path: str):
        """Save context to JSON file"""
        try:
            context_data = {
                "project_path": str(self.project_path),
                "project_summary": self.project_summary,
                "files": {
                    path: {
                        "current_content": ctx.current_content,
                        "versions": [
                            {
                                "content": v.content,
                                "timestamp": v.timestamp.isoformat(),
                                "reason": v.reason,
                                "error": v.error,
                                "version_number": v.version_number
                            }
                            for v in ctx.versions
                        ],
                        "dependencies": ctx.dependencies,
                        "dependents": ctx.dependents,
                        "error_count": ctx.error_count,
                        "last_error": ctx.last_error
                    }
                    for path, ctx in self.files.items()
                },
                "conversation_history": self.conversation_history
            }
            
            with open(output_path, 'w') as f:
                json.dump(context_data, f, indent=2)
            
            logger.info(f"Context saved to: {output_path}")
            
        except Exception as e:
            logger.error(f"Failed to save context: {str(e)}")
            raise FileOperationError(f"Failed to save context: {str(e)}")
    
    def _get_relative_path(self, file_path: str) -> str:
        """Convert to relative path"""
        try:
            return str(Path(file_path).relative_to(self.project_path))
        except ValueError:
            return Path(file_path).name
