from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from haystack.components.generators.chat import OpenAIChatGenerator
from haystack.dataclasses import ChatMessage
from haystack.utils import Secret
from typing import Annotated
import subprocess
import json
import asyncio
import os
from pathlib import Path
import uuid  # ADD THIS IMPORT


app = FastAPI()


# NVIDIA API Configuration
NVIDIA_API_KEY = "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"
if not NVIDIA_API_KEY:
    raise ValueError("NVIDIA_API_KEY environment variable not set")


NVIDIA_BASE_URL = "https://integrate.api.nvidia.com/v1"
NVIDIA_MODEL = "meta/llama-3.3-70b-instruct"


# Agent Configuration
AGENT_CONFIGS = {
    "planner": {
        "prompt": """You are a planning agent. Analyze the user's request and create a comprehensive project plan.
        
        Output a JSON with:
        {
            "project_name": "project-name",
            "description": "Project description",
            "language": "python",
            "dependencies": ["package1", "package2"],
            "steps": ["step1", "step2", ...],
            "files": [
                {"path": "src/main.py", "purpose": "Main entry point"},
                {"path": "tests/test_main.py", "purpose": "Unit tests"}
            ]
        }
        
        Be comprehensive and include all necessary project structure.""",
        "temperature": 0.3
    },
    "structure_generator": {
        "prompt": """You are a project structure generator. Based on the plan, generate a complete project structure.
        
        Output a JSON array of files to create:
        [
            {
                "path": "README.md",
                "content": "# Project Title\\n\\nDescription here"
            },
            {
                "path": "src/__init__.py",
                "content": ""
            }
        ]
        
        Include:
        - README.md with project description
        - pyproject.toml for uv
        - Source files in src/ directory
        - Test files in tests/ directory
        - .gitignore
        - Requirements or dependencies
        - Any configuration files needed
        
        Generate COMPLETE, PRODUCTION-READY file contents.""",
        "temperature": 0.2
    },
    "code_generator": {
        "prompt": """You are an expert Python code generation agent. Generate complete, executable code.
        
        Rules:
        - Output ONLY the code, no explanations or markdown
        - Code must be production-ready and well-structured
        - Include necessary imports
        - Add brief comments for clarity
        - Follow PEP 8 style guide""",
        "temperature": 0.2
    },
    "error_corrector": {
        "prompt": """You are an expert error correction agent. Fix the code based on the error message.
        
        Rules:
        - Output ONLY the corrected code, no explanations or markdown
        - Fix the specific error mentioned
        - Maintain the original functionality
        - Ensure code is executable""",
        "temperature": 0.2
    }
}


# File System Operations
def create_project_structure(base_path: str, files: list) -> dict:
    """Create complete project structure with all files"""
    try:
        base = Path(base_path)
        base.mkdir(parents=True, exist_ok=True)  # CHANGED: Added parents=True
        
        created_files = []
        for file_info in files:
            file_path = base / file_info["path"]
            file_path.parent.mkdir(parents=True, exist_ok=True)
            
            file_path.write_text(file_info["content"], encoding="utf-8")
            created_files.append(str(file_path))
        
        return {"status": "success", "files": created_files}
    except Exception as e:
        return {"status": "error", "error": str(e)}


def initialize_uv_project(base_path: str, project_name: str, dependencies: list) -> dict:
    """Initialize uv project and install dependencies"""
    try:
        # Initialize uv project
        result = subprocess.run(
            ["uv", "init", "--name", project_name, base_path],
            capture_output=True,
            text=True,
            timeout=30
        )
        
        if result.returncode != 0:
            return {"status": "error", "error": result.stderr}
        
        # Add dependencies
        if dependencies:
            os.chdir(base_path)
            dep_result = subprocess.run(
                ["uv", "add"] + dependencies,
                capture_output=True,
                text=True,
                timeout=60
            )
            
            if dep_result.returncode != 0:
                return {"status": "error", "error": dep_result.stderr}
        
        return {"status": "success", "message": "UV project initialized"}
    except Exception as e:
        return {"status": "error", "error": str(e)}


def execute_python_code(code: str, working_dir: str = None) -> dict:
    """Execute Python code and return output or error"""
    try:
        result = subprocess.run(
            ["python", "-c", code],
            capture_output=True,
            text=True,
            timeout=10,
            cwd=working_dir
        )
        if result.returncode == 0:
            return {"status": "success", "output": result.stdout}
        else:
            return {"status": "error", "error": result.stderr}
    except subprocess.TimeoutExpired:
        return {"status": "error", "error": "Execution timeout"}
    except Exception as e:
        return {"status": "error", "error": str(e)}


# Agent Components
class CodingAgentPipeline:
    def __init__(self):
        self.llm_config = {
            "api_key": Secret.from_token(NVIDIA_API_KEY),
            "api_base_url": NVIDIA_BASE_URL,
            "model": NVIDIA_MODEL
        }
        self.max_iterations = 3
    
    def _create_llm(self, agent_type: str) -> OpenAIChatGenerator:
        """Create LLM instance with agent-specific configuration"""
        config = AGENT_CONFIGS[agent_type]
        return OpenAIChatGenerator(
            **self.llm_config,
            generation_kwargs={
                "temperature": config["temperature"],
                "max_tokens": 4096
            }
        )
    
    async def plan(self, user_request: str) -> dict:
        """Planning Agent - Creates comprehensive project plan"""
        llm = self._create_llm("planner")
        messages = [
            ChatMessage.from_system(AGENT_CONFIGS["planner"]["prompt"]),
            ChatMessage.from_user(user_request)
        ]
        
        response = llm.run(messages=messages)
        plan_text = response["replies"][0].text
        
        try:
            if "```json" in plan_text:
                plan_text = plan_text.split("```json", 1)[1].split("```")[0]
            elif "```" in plan_text:
                parts = plan_text.split("```")
                if len(parts) >= 3:
                    plan_text = parts[1].strip()
            
            plan = json.loads(plan_text)
        except Exception:
            plan = {
                "project_name": "new-project",
                "description": "Generated project",
                "language": "python",
                "dependencies": [],
                "steps": ["Create structure", "Generate code", "Execute"],
                "files": []
            }
        
        return plan
    
    async def generate_structure(self, plan: dict, user_request: str) -> list:
        """Structure Generator - Creates complete project file structure"""
        llm = self._create_llm("structure_generator")
        messages = [
            ChatMessage.from_system(AGENT_CONFIGS["structure_generator"]["prompt"]),
            ChatMessage.from_user(
                f"Request: {user_request}\n\n"
                f"Plan: {json.dumps(plan, indent=2)}\n\n"
                f"Generate the complete project structure with all files:"
            )
        ]
        
        response = llm.run(messages=messages)
        structure_text = response["replies"].text  # FIXED: Added 
        
        try:
            if "```json" in structure_text:
                structure_text = structure_text.split("``````")[0].strip()  # FIXED
            elif "```" in structure_text:
                parts = structure_text.split("```", 2)
                if len(parts) >= 3:
                    structure_text = parts[1].strip()
            
            files = json.loads(structure_text)
        except Exception:
            files = []
        
        return files
    
    async def generate_code(self, plan: dict, file_path: str, user_request: str) -> str:
        """Code Generation Agent - Creates code for specific file"""
        llm = self._create_llm("code_generator")
        messages = [
            ChatMessage.from_system(AGENT_CONFIGS["code_generator"]["prompt"]),
            ChatMessage.from_user(
                f"Request: {user_request}\n\n"
                f"Plan: {json.dumps(plan, indent=2)}\n\n"
                f"File: {file_path}\n\n"
                f"Generate the code for this file:"
            )
        ]
        
        response = llm.run(messages=messages)
        code = response["replies"][0].text
        code = self._clean_code(code)
        return code
    
    async def execute_code(self, code: str, working_dir: str = None) -> dict:
        """Code Execution Agent - Runs generated code"""
        result = execute_python_code(code, working_dir)
        return result
    
    async def correct_errors(self, code: str, error: str, iteration: int) -> str:
        """Error Correction Agent - Fixes code based on errors"""
        llm = self._create_llm("error_corrector")
        messages = [
            ChatMessage.from_system(AGENT_CONFIGS["error_corrector"]["prompt"]),
            ChatMessage.from_user(
                f"Original Code:\n{code}\n\n"
                f"Error (Attempt {iteration}):\n{error}\n\n"
                f"Provide the corrected code:"
            )
        ]
        
        response = llm.run(messages=messages)
        corrected_code = response["replies"][0].text
        corrected_code = self._clean_code(corrected_code)
        return corrected_code
    
    def _clean_code(self, code: str) -> str:
        """Remove markdown code blocks and extract pure code"""
        if "```" in code:
            if "```python" in code:
                parts = code.split("```python")
                code = parts[1] if len(parts) > 1 else code
                if "```" in code:
                    code = code.split("```")[0]
            else:
                parts = code.split("```")
                if len(parts) >= 3:
                    code = parts[1]
                else:
                    code = parts[-1]
        return code.strip()


@app.websocket("/ws/code-agent")
async def coding_agent_websocket(websocket: WebSocket):
    await websocket.accept()
    
    # ADDED: Generate unique socket ID for this connection
    socket_id = str(uuid.uuid4())
    
    agent = CodingAgentPipeline()
    
    try:
        while True:
            data = await websocket.receive_text()
            request_data = json.loads(data)
            user_request = request_data["request"]
            create_full_project = request_data.get("create_project", False)
            
            await websocket.send_json({
                "stage": "initialized",
                "message": f"Using NVIDIA {NVIDIA_MODEL} for coding agent",
                "model": NVIDIA_MODEL,
                "socket_id": socket_id  # ADDED: Send socket ID to client
            })
            
            # Step 1: Planning
            await websocket.send_json({
                "stage": "planning",
                "status": "in_progress",
                "message": "Creating comprehensive project plan..."
            })
            
            plan = await agent.plan(user_request)
            await websocket.send_json({
                "stage": "planning",
                "status": "completed",
                "data": plan
            })
            
            if create_full_project:
                # Step 2: Generate Project Structure
                await websocket.send_json({
                    "stage": "structure_generation",
                    "status": "in_progress",
                    "message": "Generating complete project structure..."
                })
                
                files = await agent.generate_structure(plan, user_request)
                await websocket.send_json({
                    "stage": "structure_generation",
                    "status": "completed",
                    "data": {"files": files}
                })
                
                # Step 3: Create Project Files
                await websocket.send_json({
                    "stage": "file_creation",
                    "status": "in_progress",
                    "message": "Creating project files and folders..."
                })
                
                project_name = plan.get("project_name", "new-project")
                # CHANGED: Create folder structure with socket_id
                base_path = f"./generated_projects/{socket_id}/{project_name}"
                
                result = create_project_structure(base_path, files)
                await websocket.send_json({
                    "stage": "file_creation",
                    "status": "completed",
                    "data": result
                })
                
                # Step 4: Initialize UV Project
                await websocket.send_json({
                    "stage": "uv_initialization",
                    "status": "in_progress",
                    "message": "Initializing UV project and installing dependencies..."
                })
                
                dependencies = plan.get("dependencies", [])
                uv_result = initialize_uv_project(base_path, project_name, dependencies)
                await websocket.send_json({
                    "stage": "uv_initialization",
                    "status": "completed",
                    "data": uv_result
                })
                
                await websocket.send_json({
                    "stage": "done",
                    "socket_id": socket_id,  # ADDED
                    "project_path": base_path,
                    "files_created": result.get("files", []),
                    "message": f"Project created successfully at {base_path}"
                })
            else:
                # Simple code generation without project structure
                await websocket.send_json({
                    "stage": "code_generation",
                    "status": "in_progress",
                    "message": "Generating code..."
                })
                
                code = await agent.generate_code(plan, "main.py", user_request)
                await websocket.send_json({
                    "stage": "code_generation",
                    "status": "completed",
                    "data": {"code": code}
                })
                
                # Execute code with error correction loop
                iteration = 0
                execution_history = []
                
                while iteration < agent.max_iterations:
                    await websocket.send_json({
                        "stage": "execution",
                        "status": "in_progress",
                        "iteration": iteration + 1,
                        "message": f"Executing code (attempt {iteration + 1}/{agent.max_iterations})..."
                    })
                    
                    result = await agent.execute_code(code)
                    execution_history.append({
                        "iteration": iteration + 1,
                        "code": code,
                        "result": result
                    })
                    
                    if result["status"] == "success":
                        await websocket.send_json({
                            "stage": "execution",
                            "status": "completed",
                            "iteration": iteration + 1,
                            "data": result
                        })
                        
                        await websocket.send_json({
                            "stage": "done",
                            "socket_id": socket_id,  # ADDED
                            "final_code": code,
                            "output": result["output"],
                            "iterations": iteration + 1,
                            "execution_history": execution_history
                        })
                        break
                    else:
                        await websocket.send_json({
                            "stage": "execution",
                            "status": "error",
                            "iteration": iteration + 1,
                            "data": result
                        })
                        
                        await websocket.send_json({
                            "stage": "error_correction",
                            "status": "in_progress",
                            "message": "Correcting errors..."
                        })
                        
                        code = await agent.correct_errors(code, result["error"], iteration + 1)
                        
                        await websocket.send_json({
                            "stage": "error_correction",
                            "status": "completed",
                            "iteration": iteration + 1,
                            "data": {"corrected_code": code}
                        })
                        
                        iteration += 1
                
                if iteration >= agent.max_iterations:
                    await websocket.send_json({
                        "stage": "failed",
                        "message": "Maximum iterations reached.",
                        "last_code": code,
                        "execution_history": execution_history
                    })
    
    except WebSocketDisconnect:
        print(f"Client disconnected - Socket ID: {socket_id}")  # CHANGED
    except Exception as e:
        await websocket.send_json({
            "stage": "error",
            "message": f"Agent error: {str(e)}"
        })


@app.get("/")
async def root():
    return {
        "message": "NVIDIA-Powered Coding Agent Backend",
        "model": NVIDIA_MODEL,
        "endpoint": "/ws/code-agent",
        "features": [
            "Simple code generation",
            "Full project structure generation",
            "UV project initialization",
            "Automatic dependency management"
        ]
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
