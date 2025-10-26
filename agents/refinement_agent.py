from agents.base_agent import BaseAgent
from models import FileStructure, ConversationContext
from typing import List
import json


class RefinementAgent(BaseAgent):
    """Agent for iterative refinement using Haystack Agent"""
    
    def __init__(self):
        super().__init__(temperature=0.2)
    
    def get_system_prompt(self) -> str:
        return """You are an expert code refinement agent.

### TASK
Make TARGETED modifications to existing code.

### REQUIREMENTS
- Understand existing codebase context
- Make precise, targeted changes
- Maintain code quality
- Only modify what's necessary
- Preserve existing functionality

Output the COMPLETE modified file content."""
    
    def get_tools(self) -> List:
        """Tools for refinement"""
        # Future: Add code analysis, diff tools via MCP
        return []
    
    async def execute(
        self,
        target_file: str,
        modification_request: str,
        context: ConversationContext
    ) -> FileStructure:
        """Refine specific file"""
        
        current_file = next(
            (f for f in context.current_files if f.path == target_file),
            None
        )
        
        if not current_file:
            raise ValueError(f"File {target_file} not found")
        
        conversation = "\n".join([
            f"{msg['role']}: {msg['content']}"
            for msg in context.conversation_history[-5:]
        ])
        
        prompt = f"""
PROJECT: {context.project_name}
FILE: {target_file}

CURRENT CONTENT:
{current_file.content}

CONVERSATION HISTORY:
{conversation}

MODIFICATION REQUEST: {modification_request}

Provide the complete modified file content.
"""
        
        response = await self.run_with_timeout(prompt)
        
        text = self.extract_text_from_response(response)
        
        refined_code = self.clean_code(text)
        
        return FileStructure(
            path=target_file,
            content=refined_code
        )
    
    async def add_feature(
        self,
        feature_description: str,
        context: ConversationContext
    ) -> List[FileStructure]:
        """Add new feature to project"""
        
        current_structure = "\n".join([
            f"- {f.path}" for f in context.current_files
        ])
        
        prompt = f"""
PROJECT: {context.project_name}

CURRENT STRUCTURE:
{current_structure}

ADD FEATURE: {feature_description}

Output JSON array of files to create/modify:
[{{"path": "file.py", "content": "code"}}]
"""
        
        response = await self.run_with_timeout(prompt)
        
        text = self.extract_text_from_response(response)
        
        files_text = self.extract_json_from_text(text)
        files_data = json.loads(files_text)
        
        return [FileStructure(**file) for file in files_data]
