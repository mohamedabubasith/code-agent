import os
from pathlib import Path
from typing import Dict, List
from ..core.config import get_settings
from ..core.exceptions import FileOperationError
from ..core.logging_config import get_logger

logger = get_logger(__name__)

class FileService:
    """
    Service for file system operations
    Handles creating, reading, writing files and directories
    """
    
    def __init__(self):
        self.settings = get_settings()
        self.output_dir = Path(self.settings.OUTPUT_BASE_DIR)
        self.output_dir.mkdir(exist_ok=True)
    
    def create_project_structure(
        self,
        project_name: str,
        folder_structure: Dict[str, List[str]]
    ) -> str:
        """
        Create complete folder structure for project
        
        Args:
            project_name: Name of project
            folder_structure: Dict mapping folders to their contents
            
        Returns:
            Absolute path to project directory
            
        Raises:
            FileOperationError: If creation fails
        """
        try:
            project_path = self.output_dir / project_name
            project_path.mkdir(parents=True, exist_ok=True)
            
            logger.info(f"Creating project structure at: {project_path}")
            
            for folder, items in folder_structure.items():
                # Handle root folder
                if folder == "root":
                    folder_path = project_path
                else:
                    folder_path = project_path / folder
                    folder_path.mkdir(parents=True, exist_ok=True)
                
                # Create files/subfolders
                for item in items:
                    if '.' in item:  # It's a file
                        file_path = folder_path / item
                        file_path.touch(exist_ok=True)
                    else:  # It's a subfolder
                        subfolder_path = folder_path / item
                        subfolder_path.mkdir(exist_ok=True)
            
            logger.info(f"Project structure created: {project_path}")
            return str(project_path)
            
        except Exception as e:
            logger.error(f"Failed to create project structure: {str(e)}")
            raise FileOperationError(f"Failed to create project: {str(e)}")
    
    def write_file(self, file_path: str, content: str) -> None:
        """
        Write content to file
        
        Args:
            file_path: Path to file
            content: Content to write
            
        Raises:
            FileOperationError: If write fails
        """
        try:
            path = Path(file_path)
            path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(path, 'w', encoding='utf-8') as f:
                f.write(content)
            
            logger.info(f"File written: {file_path} ({len(content)} chars)")
            
        except Exception as e:
            logger.error(f"Failed to write file {file_path}: {str(e)}")
            raise FileOperationError(f"Failed to write file: {str(e)}")
    
    def read_file(self, file_path: str) -> str:
        """
        Read content from file
        
        Args:
            file_path: Path to file
            
        Returns:
            File content
            
        Raises:
            FileOperationError: If read fails
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            logger.info(f"File read: {file_path} ({len(content)} chars)")
            return content
            
        except Exception as e:
            logger.error(f"Failed to read file {file_path}: {str(e)}")
            raise FileOperationError(f"Failed to read file: {str(e)}")
    
    def file_exists(self, file_path: str) -> bool:
        """Check if file exists"""
        return Path(file_path).exists()
    
    def get_file_size(self, file_path: str) -> int:
        """Get file size in bytes"""
        return Path(file_path).stat().st_size
