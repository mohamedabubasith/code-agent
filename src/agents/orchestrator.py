import asyncio
import time
import traceback
from typing import Optional, Dict, List, Any
from fastapi import WebSocket
from src.agents.planner_agent import PlannerAgent
from src.agents.coder_agent import CoderAgent
from src.agents.fixer_agent import FixerAgent
from src.services.llm_service import get_llm
from src.tools.file_tools import read_file
import json

class OrchestratorAgent:
    """Main orchestrator that coordinates all agents"""
    
    def __init__(self, websocket: Optional[WebSocket] = None):
        llm = get_llm()
        self.planner = PlannerAgent(llm)
        self.coder = CoderAgent(llm)
        self.fixer = FixerAgent(llm)
        self.websocket = websocket
        self.conversation_history: List[Dict[str, Any]] = []
    
    async def stream_update(self, message: str, type: str = "info", data: Dict = None):
        """Send updates to WebSocket client"""
        if self.websocket:
            try:
                payload = {
                    "type": type,
                    "content": message,
                    "timestamp": time.time()
                }
                if data:
                    payload["data"] = data
                
                await self.websocket.send_json(payload)
                print(f"[Server] [{type}] {message}")
            except Exception as e:
                print(f"Error sending WebSocket message: {e}")
                raise
    
    async def execute_workflow(self, user_request: str):
        """Execute the complete multi-agent workflow"""
        try:
            print(f"\n[Server] Received request: {user_request}")
            
            # Store in conversation history
            self.conversation_history.append({
                "role": "user",
                "content": user_request,
                "timestamp": time.time()
            })
            
            # Phase 1: Planning
            await self.stream_update("🎯 Analyzing your request and creating project plan...", "planning")
            
            plan_result = await self.planner.execute({"user_request": user_request})
            
            if plan_result['status'] != 'success':
                error = plan_result.get('error', 'Unknown error')
                print(f"[Server] Planning failed: {error}")
                await self.stream_update(f"❌ Planning failed: {error}", "error")
                await self.stream_update("", "complete")
                return
            
            plan = plan_result['plan']
            
            # Send plan with data
            await self.stream_update(
                f"✅ Plan created: {plan['project_name']} with {len(plan['files'])} files",
                "plan_complete",
                data={"plan": plan}
            )
            
            # Phase 2: Code Generation
            await self.stream_update("💻 Generating code for all files...", "coding")
            
            code_tasks = [
                self.coder.execute({
                    "filename": file['filename'],
                    "purpose": file['purpose'],
                    "dependencies": file.get('dependencies', [])
                })
                for file in plan['files']
            ]
            
            code_results = await asyncio.gather(*code_tasks, return_exceptions=True)
            
            # Filter out exceptions and send code
            successful_results = []
            for i, result in enumerate(code_results):
                if isinstance(result, Exception):
                    print(f"[Server] Code generation error: {result}")
                    await self.stream_update(f"⚠️ Code generation error for file {i+1}: {str(result)}", "warning")
                elif result.get('status') == 'success':
                    successful_results.append(result)
                    # Send generated code
                    await self.stream_update(
                        f"Generated {result['filename']}",
                        "file_generated",
                        data={
                            "filename": result['filename'],
                            "code": result['code']
                        }
                    )
            
            await self.stream_update(
                f"✅ Generated {len(successful_results)}/{len(plan['files'])} files successfully",
                "code_complete"
            )
            
            if not successful_results:
                await self.stream_update("❌ No files were generated successfully", "error")
                await self.stream_update("", "complete")
                return
            
            # Phase 3: Testing & Fixing
            await self.stream_update("🔧 Testing and fixing code...", "fixing")
            
            for filename in plan['execution_order']:
                try:
                    code_result = next((r for r in successful_results if r.get('filename') == filename), None)
                    
                    if not code_result:
                        await self.stream_update(f"⚠️ Skipping {filename} (not found)", "warning")
                        continue
                    
                    await self.stream_update(f"🧪 Testing {filename}...", "test")
                    
                    fix_result = await self.fixer.execute({
                        "filename": filename,
                        "code": code_result['code']
                    })
                    
                    # Read the final code (may have been fixed)
                    final_code = read_file(filename)
                    
                    if fix_result['status'] == 'success':
                        await self.stream_update(
                            f"✅ {filename} works! (attempts: {fix_result.get('attempts', 1)})",
                            "success",
                            data={
                                "filename": filename,
                                "code": final_code,
                                "output": fix_result.get('output', '')
                            }
                        )
                    elif fix_result['status'] == 'failed':
                        await self.stream_update(
                            f"⚠️ {filename} has issues: {fix_result.get('last_error', 'Unknown')}",
                            "warning",
                            data={
                                "filename": filename,
                                "code": final_code,
                                "error": fix_result.get('last_error', '')
                            }
                        )
                    else:
                        await self.stream_update(
                            f"❌ {filename} error: {fix_result.get('error', 'Unknown')}",
                            "error",
                            data={
                                "filename": filename,
                                "error": fix_result.get('error', '')
                            }
                        )
                        
                except Exception as e:
                    error_msg = f"Testing {filename} failed: {str(e)}\n{traceback.format_exc()}"
                    print(f"[Server] {error_msg}")
                    await self.stream_update(f"❌ {filename} testing failed: {str(e)}", "error")
            
            await self.stream_update("🎉 Project generation complete!", "complete")
            print("[Server] Workflow completed successfully")
            
        except Exception as e:
            error_msg = f"Workflow error: {str(e)}\n{traceback.format_exc()}"
            print(f"[Server] {error_msg}")
            try:
                await self.stream_update(f"❌ Workflow error: {str(e)}", "error")
                await self.stream_update("", "complete")
            except:
                pass
