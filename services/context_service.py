from typing import Dict, Optional
from models import ConversationContext, FileStructure
import json
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


class ContextService:
    """Service for persisting conversation contexts"""
    
    def __init__(self, storage_dir: str = "./generated_projects"):
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
    
    def save_context(self, socket_id: str, context: ConversationContext) -> bool:
        """Save context to disk"""
        try:
            # Save in socket_id directory, not project subdirectory
            context_file = self.storage_dir / socket_id / ".context.json"
            logger.info(f"💾 Saving context to: {context_file}")
            
            context_file.parent.mkdir(parents=True, exist_ok=True)
            
            # Convert to serializable format
            context_data = {
                "project_name": context.project_name,
                "current_files": [
                    {"path": f.path, "content": f.content}
                    for f in context.current_files
                ],
                "conversation_history": context.conversation_history,
                "iteration_count": context.iteration_count
            }
            
            with open(context_file, 'w', encoding='utf-8') as f:
                json.dump(context_data, f, indent=2)
            
            # Verify it was written
            if context_file.exists():
                file_size = context_file.stat().st_size
                logger.info(f"✅ Context saved successfully")
                logger.info(f"   Socket ID: {socket_id}")
                logger.info(f"   Files: {len(context.current_files)}")
                logger.info(f"   File size: {file_size} bytes")
                logger.info(f"   Full path: {context_file.absolute()}")
                return True
            else:
                logger.error(f"❌ Context file not found after save!")
                return False
            
        except Exception as e:
            logger.error(f"❌ Failed to save context: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def load_context(self, socket_id: str) -> Optional[ConversationContext]:
        """Load context from disk"""
        try:
            # Load from socket_id directory, not project subdirectory
            context_file = self.storage_dir / socket_id / ".context.json"
            
            logger.info(f"🔍 Looking for context at: {context_file}")
            logger.info(f"   Absolute path: {context_file.absolute()}")
            logger.info(f"   Exists: {context_file.exists()}")
            
            if not context_file.exists():
                logger.warning(f"❌ Context file not found for socket_id: {socket_id}")
                
                # Debug: List all files in socket_id directory
                socket_dir = self.storage_dir / socket_id
                if socket_dir.exists():
                    logger.info(f"   Socket directory exists: {socket_dir}")
                    logger.info(f"   Files in directory:")
                    for item in socket_dir.rglob("*"):
                        logger.info(f"     - {item}")
                else:
                    logger.warning(f"   Socket directory doesn't exist: {socket_dir}")
                
                return None
            
            with open(context_file, 'r', encoding='utf-8') as f:
                context_data = json.load(f)
            
            # Reconstruct context
            context = ConversationContext(
                project_name=context_data["project_name"],
                current_files=[
                    FileStructure(path=f["path"], content=f["content"])
                    for f in context_data["current_files"]
                ],
                conversation_history=context_data["conversation_history"],
                iteration_count=context_data["iteration_count"]
            )
            
            logger.info(f"✅ Loaded context for socket_id: {socket_id}")
            logger.info(f"   Project: {context.project_name}")
            logger.info(f"   Files: {len(context.current_files)}")
            logger.info(f"   Iterations: {context.iteration_count}")
            
            return context
            
        except Exception as e:
            logger.error(f"❌ Failed to load context: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def context_exists(self, socket_id: str) -> bool:
        """Check if context exists for socket_id"""
        context_file = self.storage_dir / socket_id / ".context.json"
        exists = context_file.exists()
        logger.info(f"Context exists check for {socket_id}: {exists}")
        logger.info(f"  Path: {context_file.absolute()}")
        return exists
