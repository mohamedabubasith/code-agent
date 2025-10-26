from pathlib import Path
from typing import List, Dict
from models import FileStructure


class FileService:
    """File system operations service"""
    
    @staticmethod
    def create_project_structure(base_path: str, files: List[FileStructure]) -> Dict:
        """Create complete project structure"""
        try:
            base = Path(base_path)
            base.mkdir(parents=True, exist_ok=True)
            
            created_files = []
            for file_struct in files:
                file_path = base / file_struct.path
                file_path.parent.mkdir(parents=True, exist_ok=True)
                file_path.write_text(file_struct.content, encoding="utf-8")
                created_files.append(str(file_path))
            
            return {"status": "success", "files": created_files}
        except Exception as e:
            return {"status": "error", "error": str(e)}
