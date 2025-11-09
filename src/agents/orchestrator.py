import asyncio
import time
import traceback
from typing import Optional, Dict, List, Any
from fastapi import WebSocket
from src.agents.planner_agent import PlannerAgent
from src.agents.coder_agent import CoderAgent
from src.agents.fixer_agent import FixerAgent
from src.services.llm_service import get_llm
from src.tools.file_tools import read_file, list_files, get_all_files_content, write_file
from src.config import settings


class OrchestratorAgent:
    """Main orchestrator that coordinates all agents with context awareness"""
    
    def __init__(self, websocket: Optional[WebSocket] = None, session_id: str = None):
        llm = get_llm()
        self.planner = PlannerAgent(llm)
        self.coder = CoderAgent(llm)
        self.fixer = FixerAgent(llm)
        self.websocket = websocket
        self.session_id = session_id or settings.generate_session_id()
        self.user_folder = settings.get_user_folder(self.session_id)
        self.conversation_history: List[Dict[str, Any]] = []
        self.current_project: Optional[Dict[str, Any]] = None
        self.llm = llm
        
        print(f"[Orchestrator] User session: {self.session_id}")
        print(f"[Orchestrator] User folder: {self.user_folder}")
    
    async def stream_update(self, message: str, type: str = "info", data: Dict = None):
        """Send updates to WebSocket client"""
        if self.websocket:
            try:
                payload = {
                    "type": type,
                    "content": message,
                    "timestamp": time.time(),
                    "session_id": self.session_id
                }
                if data:
                    payload["data"] = data
                
                await self.websocket.send_json(payload)
                print(f"[Server] [{type}] {message}")
            except Exception as e:
                print(f"Error sending WebSocket message: {e}")
                raise
    
    async def analyze_request_intent(self, user_request: str) -> Dict[str, Any]:
        """Determine if user wants to modify existing files or create new ones"""
        existing_files_list = list_files(self.user_folder)
        
        if existing_files_list == "No files found.":
            return {
                "intent": "create_new",
                "files_to_modify": [],
                "files_to_create": [],
                "reasoning": "No existing files"
            }
        
        # Get all existing file contents
        files_content = get_all_files_content(self.user_folder)
        files_list = list(files_content.keys())
        
        # Ask LLM to analyze intent with strict rules
        analysis_prompt = f"""You are analyzing a user request for an existing project.

EXISTING FILES IN PROJECT:
{chr(10).join([f"- {name}" for name in files_list])}

USER REQUEST: "{user_request}"

STRICT RULES:
1. If request mentions "add", "create", "new", "another", "additional" → ONLY create NEW files
2. If request mentions "fix", "update", "change", "modify", "improve" EXISTING functionality → modify existing files
3. If request is about adding NEW features/components → create NEW files
4. NEVER recreate files that already exist unless explicitly asked to "recreate" or "rewrite"
5. When creating new files, DO NOT recreate supporting files (models.py, routes.py, etc) if they exist

Return ONLY this JSON:
{{
    "intent": "modify_existing" | "create_new" | "both",
    "files_to_modify": ["existing_file.py"],
    "files_to_create": ["completely_new_file.py"],
    "reasoning": "one sentence explanation"
}}

Examples:
- "Add error handling" → modify_existing (improve existing code)
- "Create user authentication" → create_new (new feature, new files like auth.py)
- "Fix the bug in routes" → modify_existing (fix existing routes.py)
- "Add a new admin dashboard" → create_new (new feature, new files)"""

        try:
            response = await self.llm.ainvoke([
                {"role": "user", "content": analysis_prompt}
            ])
            
            import json
            import re
            json_match = re.search(r'\{[\s\S]*?\}', response.content)
            if json_match:
                result = json.loads(json_match.group())
                print(f"[Orchestrator] Intent: {result['intent']} - {result['reasoning']}")
                print(f"[Orchestrator] Modify: {result.get('files_to_modify', [])}")
                print(f"[Orchestrator] Create: {result.get('files_to_create', [])}")
                
                # Filter out existing files from files_to_create
                result['files_to_create'] = [
                    f for f in result.get('files_to_create', []) 
                    if f not in files_list
                ]
                
                return result
            
            return {
                "intent": "modify_existing",
                "files_to_modify": files_list,
                "files_to_create": [],
                "reasoning": "Defaulting to modify existing"
            }
        except Exception as e:
            print(f"[Orchestrator] Intent error: {e}")
            return {
                "intent": "modify_existing",
                "files_to_modify": files_list,
                "files_to_create": [],
                "reasoning": "Error in analysis"
            }

    async def handle_modifications(self, user_request: str, files_to_modify: List[str]):
        """Handle modifications to existing files"""
        await self.stream_update(f"🔄 Modifying {len(files_to_modify)} existing file(s)...", "modifying")
        
        files_content = get_all_files_content(self.user_folder)
        
        for filename in files_to_modify:
            if filename not in files_content:
                await self.stream_update(f"⚠️ File {filename} not found, skipping", "warning")
                continue
            
            current_code = files_content[filename]
            
            modify_prompt = f"""Modify this Python file based on the user's request:

User Request: "{user_request}"

Current code in {filename}:
{current_code}

Return ONLY the complete modified code, no explanations or markdown blocks."""

            try:
                response = await self.coder.llm.ainvoke([
                    {"role": "system", "content": self.coder.system_prompt},
                    {"role": "user", "content": modify_prompt}
                ])
                
                # Clean code
                code = response.content
                if "```python" in code:
                    code = code.split("```python")[1].split("```")[0].strip()
                elif "```" in code:
                    code = code.split("```")[1].split("```")[0].strip()
                
                # Write and test
                write_file(self.user_folder, filename, code)
                
                await self.stream_update(
                    f"Modified {filename}",
                    "file_generated",
                    data={"filename": filename, "code": code}
                )
                
                # Test the file
                await self.stream_update(f"🧪 Testing {filename}...", "test")
                fix_result = await self.fixer.execute({
                    "filename": filename,
                    "code": code,
                    "base_folder": self.user_folder
                })
                
                final_code = read_file(self.user_folder, filename)
                
                if fix_result['status'] == 'success':
                    await self.stream_update(
                        f"✅ {filename} updated successfully!",
                        "success",
                        data={"filename": filename, "code": final_code, "output": fix_result.get('output', '')}
                    )
                else:
                    await self.stream_update(
                        f"⚠️ {filename} has issues",
                        "warning",
                        data={"filename": filename, "code": final_code, "error": fix_result.get('error', '')}
                    )
                    
            except Exception as e:
                await self.stream_update(f"❌ Error modifying {filename}: {str(e)}", "error")
    
    async def execute_workflow(self, user_request: str):
        """Execute context-aware workflow"""
        try:
            print(f"\n[Server] Session {self.session_id} - Request: {user_request}")
            
            self.conversation_history.append({
                "role": "user",
                "content": user_request,
                "timestamp": time.time()
            })
            
            # Analyze intent
            intent_analysis = await self.analyze_request_intent(user_request)
            print(f"[Server] Intent: {intent_analysis}")
            
            # Handle modifications if needed
            if intent_analysis["intent"] in ["modify_existing", "both"]:
                await self.handle_modifications(user_request, intent_analysis["files_to_modify"])
            
            # Handle new file creation if needed
            if intent_analysis["intent"] in ["create_new", "both"]:
                # Phase 1: Planning
                await self.stream_update("🎯 Planning new files...", "planning")
                
                existing_files = list_files(self.user_folder)
                planning_context = f"\nExisting files: {existing_files}" if existing_files != "No files found." else ""
                
                plan_result = await self.planner.execute({
                    "user_request": user_request + planning_context
                })
                
                if plan_result['status'] != 'success':
                    await self.stream_update(f"❌ Planning failed: {plan_result.get('error')}", "error")
                    await self.stream_update("", "complete")
                    return
                
                plan = plan_result['plan']
                self.current_project = plan
                
                await self.stream_update(
                    f"✅ Plan: {len(plan['files'])} new file(s)",
                    "plan_complete",
                    data={"plan": plan}
                )
                
                # Phase 2: Code Generation
                await self.stream_update("💻 Generating new files...", "coding")
                
                for file_info in plan['files']:
                    code_result = await self.coder.execute({
                        "filename": file_info['filename'],
                        "purpose": file_info['purpose'],
                        "dependencies": file_info.get('dependencies', [])
                    })
                    
                    if code_result['status'] == 'success':
                        write_file(self.user_folder, file_info['filename'], code_result['code'])
                        await self.stream_update(
                            f"Generated {file_info['filename']}",
                            "file_generated",
                            data={"filename": file_info['filename'], "code": code_result['code']}
                        )
                
                # Phase 3: Testing & Fixing (REVERSE ORDER - dependencies first)
                await self.stream_update("🔧 Testing and fixing files...", "fixing")
                
                # Test in reverse order (dependencies before files that use them)
                test_order = list(reversed(plan['execution_order']))
                print(f"[Orchestrator] Testing order (reversed): {test_order}")

                for filename in test_order:
                    try:
                        await self.stream_update(f"🧪 Testing {filename}...", "test")
                        
                        code = read_file(self.user_folder, filename)
                        if not code or code.startswith("File"):
                            await self.stream_update(f"⚠️ {filename} not found, skipping", "warning")
                            continue
                        
                        # Run fixer
                        fix_result = await self.fixer.execute({
                            "filename": filename,
                            "code": code,
                            "base_folder": self.user_folder
                        })
                        
                        # Read final code
                        final_code = read_file(self.user_folder, filename)
                        
                        if fix_result['status'] == 'success':
                            await self.stream_update(
                                f"✅ {filename} works! ({fix_result.get('attempts', 1)} attempt(s))",
                                "success",
                                data={
                                    "filename": filename,
                                    "code": final_code,
                                    "output": fix_result.get('output', 'No output')
                                }
                            )
                        elif fix_result['status'] == 'failed':
                            error_msg = fix_result.get('last_error', 'Unknown error')
                            error_display = error_msg[:500] + "..." if len(error_msg) > 500 else error_msg
                            
                            await self.stream_update(
                                f"⚠️ {filename} has dependency issues",
                                "warning",
                                data={
                                    "filename": filename,
                                    "code": final_code,
                                    "error": error_display
                                }
                            )
                        else:
                            error_msg = fix_result.get('error', 'Unknown error')
                            await self.stream_update(
                                f"❌ {filename} error: {error_msg[:200]}",
                                "error",
                                data={
                                    "filename": filename,
                                    "code": final_code,
                                    "error": error_msg
                                }
                            )
                            
                    except Exception as e:
                        error_msg = f"Exception testing {filename}: {str(e)}"
                        print(f"[Server] {error_msg}")
                        await self.stream_update(f"❌ {filename}: {error_msg}", "error")

            await self.stream_update("🎉 Complete!", "complete")
            
        except Exception as e:
            error_msg = f"Error: {str(e)}\n{traceback.format_exc()}"
            print(f"[Server] {error_msg}")
            await self.stream_update(f"❌ {str(e)}", "error")
            await self.stream_update("", "complete")
