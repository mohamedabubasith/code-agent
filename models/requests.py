from pydantic import BaseModel, Field
from typing import Optional


class CodeGenerationRequest(BaseModel):
    """Request model for code generation"""
    request: str = Field(..., description="User's coding request")
    create_project: bool = Field(False, description="Whether to create full project structure")
    mode: str = Field(default="create", description="Mode: create, refine, modify")
    target_file: Optional[str] = Field(None, description="File to refine (for refine mode)")
    context: Optional[str] = Field(None, description="Additional context for refinement")
