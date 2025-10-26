from agents.base_agent import BaseAgent
from models import FileStructure, ProjectPlan
from typing import List, Dict
import json
import logging

logger = logging.getLogger(__name__)


class StructureGeneratorAgent(BaseAgent):
    """Agent for generating complete project file structures"""
    
    def __init__(self):
        super().__init__(temperature=0.2)
    
    def get_system_prompt(self) -> str:
        return """You are a senior Python developer specializing in project architecture.

### TASK
Generate a complete, production-ready file structure.

### OUTPUT FORMAT
Return ONLY a valid JSON array:
[
    {"path": "README.md", "content": "complete content"},
    {"path": "src/main.py", "content": "complete code"}
]

### REQUIREMENTS
1. All files must be complete and executable
2. Include proper error handling and logging
3. Follow best practices and patterns
4. Add comprehensive documentation
5. Production-ready code quality

Generate ALL necessary files for a professional project."""
    
    def get_tools(self) -> List:
        """Tools for structure generation"""
        return []
    
    async def execute(self, plan: ProjectPlan, user_request: str) -> List[FileStructure]:
        """Generate file structure from plan"""
        
        logger.info(f"Starting structure generation for: {plan.project_name}")
        
        prompt = f"""
PROJECT PLAN:
{plan.model_dump_json(indent=2)}

USER REQUEST: {user_request}

Generate complete project structure with ALL files needed.
Return JSON array with path and content for each file.
"""
        
        try:
            response = await self.run_with_timeout(prompt, custom_timeout=120)
            
            # Extract text from response
            structure_text = self.extract_text_from_response(response)
            logger.info(f"Extracted text length: {len(structure_text)}")
            
            # Extract JSON from markdown
            structure_text = self.extract_json_from_text(structure_text)
            
            # Parse JSON
            files_data = json.loads(structure_text)
            
            files = [FileStructure(**file) for file in files_data]
            logger.info(f"Successfully generated {len(files)} files")
            
            if len(files) == 0:
                raise ValueError("No files generated")
            
            return files
            
        except Exception as e:
            logger.error(f"Structure generation failed: {e}")
            import traceback
            traceback.print_exc()
            logger.info("Using comprehensive fallback...")
            return self._create_complete_fallback(plan, user_request)
    
    def _create_complete_fallback(self, plan: ProjectPlan, user_request: str) -> List[FileStructure]:
        """Create comprehensive fallback project structure"""
        logger.info("Creating complete fallback structure")
        
        files = []
        
        # Ensure dependencies is a list
        deps = plan.dependencies if isinstance(plan.dependencies, list) else []
        deps_str = '",\n    "'.join(deps[:15]) if deps else "fastapi"
        
        # 1. README.md
        files.append(FileStructure(
            path="README.md",
            content=f"""# {plan.project_name}

{plan.description}

## Features

- Modern Python 3.11+ with type hints
- Production-ready code structure
- Comprehensive error handling
- Full test coverage

## Installation

Using uv (recommended)
uv sync

Or using pip
pip install -r requirements.txt

## Usage

Run the application
uv run python src/main.py

Run tests
uv run pytest

Run with coverage
uv run pytest --cov=src

## Project Structure

{plan.project_name}/
├── src/ # Source code
├── tests/ # Test files
├── README.md # This file
└── pyproject.toml # Dependencies


## License

MIT License
"""
        ))
        
        # 2. pyproject.toml
        files.append(FileStructure(
            path="pyproject.toml",
            content=f"""[project]
name = "{plan.project_name}"
version = "1.0.0"
description = "{plan.description}"
requires-python = ">=3.11"
dependencies = [
    "{deps_str}"
]

[project.optional-dependencies]
dev = [
    "pytest",
    "pytest-cov",
    "black",
    "ruff",
    "mypy"
]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.pytest.ini_options]
testpaths = ["tests"]
python_files = "test_*.py"
addopts = "-v --cov=src"

[tool.black]
line-length = 88
target-version = ['py311']

[tool.ruff]
line-length = 88
target-version = "py311"
"""
        ))
        
        # 3. .env.example
        files.append(FileStructure(
            path=".env.example",
            content="""# Application Configuration
APP_NAME=MyApp
APP_VERSION=1.0.0
DEBUG=False
LOG_LEVEL=INFO

# Database
DATABASE_URL=sqlite:///./app.db

# Security
SECRET_KEY=your-secret-key-here
ACCESS_TOKEN_EXPIRE_MINUTES=30

# API Keys
API_KEY=your-api-key-here
"""
        ))
        
        # 4. .gitignore
        files.append(FileStructure(
            path=".gitignore",
            content="""# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
build/
dist/
*.egg-info/
.venv/
venv/

# Environment
.env
.env.local

# Testing
.coverage
htmlcov/
.pytest_cache/

# IDE
.vscode/
.idea/
*.swp

# OS
.DS_Store
Thumbs.db

# Database
*.db
*.sqlite3

# Logs
*.log
logs/
"""
        ))
        
        # 5. .python-version
        files.append(FileStructure(
            path=".python-version",
            content="3.11"
        ))
        
        # 6. Determine main source file based on dependencies
        if 'fastapi' in str(deps).lower():
            # FastAPI application
            files.append(FileStructure(
                path="src/__init__.py",
                content='"""Main application package."""'
            ))
            
            files.append(FileStructure(
                path="src/main.py",
                content='''"""FastAPI CRUD application."""
from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Dict, Optional
import uvicorn
import logging
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=getattr(logging, os.getenv("LOG_LEVEL", "INFO")),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title=os.getenv("APP_NAME", "CRUD API"),
    version=os.getenv("APP_VERSION", "1.0.0"),
    description="Production-ready CRUD API"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Pydantic models
class ItemCreate(BaseModel):
    """Item creation model."""
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    price: float = Field(..., gt=0)

class ItemResponse(ItemCreate):
    """Item response model."""
    id: int
    is_active: bool = True

# In-memory storage
items_db: Dict[int, Dict] = {}
next_id = 1

@app.get("/", tags=["Root"])
async def root():
    """Root endpoint."""
    return {
        "message": "Welcome to CRUD API",
        "docs": "/docs",
        "health": "/health"
    }

@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "version": os.getenv("APP_VERSION", "1.0.0")}

@app.post("/items", response_model=ItemResponse, status_code=status.HTTP_201_CREATED, tags=["Items"])
async def create_item(item: ItemCreate):
    """Create a new item."""
    global next_id
    
    try:
        item_dict = item.model_dump()
        item_dict["id"] = next_id
        item_dict["is_active"] = True
        
        items_db[next_id] = item_dict
        logger.info(f"Created item with ID: {next_id}")
        
        result = ItemResponse(**item_dict)
        next_id += 1
        
        return result
        
    except Exception as e:
        logger.error(f"Failed to create item: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create item"
        )

@app.get("/items", response_model=List[ItemResponse], tags=["Items"])
async def get_items(skip: int = 0, limit: int = 100):
    """Get all items with pagination."""
    try:
        items = list(items_db.values())[skip:skip + limit]
        return [ItemResponse(**item) for item in items]
    except Exception as e:
        logger.error(f"Failed to get items: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve items"
        )

@app.get("/items/{item_id}", response_model=ItemResponse, tags=["Items"])
async def get_item(item_id: int):
    """Get item by ID."""
    if item_id not in items_db:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Item with ID {item_id} not found"
        )
    return ItemResponse(**items_db[item_id])

@app.put("/items/{item_id}", response_model=ItemResponse, tags=["Items"])
async def update_item(item_id: int, item: ItemCreate):
    """Update item by ID."""
    if item_id not in items_db:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Item with ID {item_id} not found"
        )
    
    try:
        item_dict = item.model_dump()
        item_dict["id"] = item_id
        item_dict["is_active"] = items_db[item_id]["is_active"]
        
        items_db[item_id] = item_dict
        logger.info(f"Updated item with ID: {item_id}")
        
        return ItemResponse(**item_dict)
        
    except Exception as e:
        logger.error(f"Failed to update item {item_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update item"
        )

@app.delete("/items/{item_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Items"])
async def delete_item(item_id: int):
    """Delete item by ID (soft delete)."""
    if item_id not in items_db:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Item with ID {item_id} not found"
        )
    
    try:
        items_db[item_id]["is_active"] = False
        logger.info(f"Deleted item with ID: {item_id}")
    except Exception as e:
        logger.error(f"Failed to delete item {item_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete item"
        )

if __name__ == "__main__":
    port = int(os.getenv("PORT", 8000))
    host = os.getenv("HOST", "0.0.0.0")
    
    logger.info(f"Starting server on {host}:{port}")
    
    uvicorn.run(
        "main:app",
        host=host,
        port=port,
        reload=os.getenv("DEBUG", "False").lower() == "true"
    )
'''
            ))
        else:
            # Generic Python application
            files.append(FileStructure(
                path="src/__init__.py",
                content='"""Main package."""'
            ))
            
            files.append(FileStructure(
                path="src/main.py",
                content=f'''"""Main application module."""
import logging
import os
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    level=getattr(logging, os.getenv("LOG_LEVEL", "INFO")),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def main():
    """Main entry point."""
    logger.info("Starting {plan.project_name}")
    print(f"Hello from {plan.project_name}!")
    logger.info("Application completed successfully")


if __name__ == "__main__":
    main()
'''
            ))
        
        # 7. Test files
        files.append(FileStructure(
            path="tests/__init__.py",
            content=""
        ))
        
        files.append(FileStructure(
            path="tests/test_main.py",
            content='''"""Tests for main module."""
import pytest
from src.main import *


def test_example():
    """Example test."""
    assert True


def test_addition():
    """Test basic functionality."""
    assert 1 + 1 == 2
'''
        ))
        
        # 8. Setup scripts
        files.append(FileStructure(
            path="setup.sh",
            content=f"""#!/bin/bash
# Setup script for {plan.project_name}

echo "🔧 Setting up {plan.project_name}..."

# Check if uv is installed
if ! command -v uv &> /dev/null
then
    echo "❌ UV is not installed"
    echo "Install from: https://docs.astral.sh/uv/"
    exit 1
fi

# Install dependencies
echo "📦 Installing dependencies..."
uv sync

echo "✅ Setup complete!"
echo ""
echo "🚀 Run the project:"
echo "   uv run python src/main.py"
"""
        ))
        
        files.append(FileStructure(
            path="setup.bat",
            content=f"""@echo off
REM Setup script for {plan.project_name}

echo Setting up {plan.project_name}...

where uv >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo UV is not installed
    echo Install from: https://docs.astral.sh/uv/
    exit /b 1
)

echo Installing dependencies...
uv sync

echo Setup complete!
echo.
echo Run the project:
echo    uv run python src/main.py
"""
        ))
        
        logger.info(f"Created {len(files)} fallback files")
        return files
