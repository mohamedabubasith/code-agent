from fastapi import WebSocket, WebSocketDisconnect
import json
import traceback
from src.agents.orchestrator import OrchestratorAgent

async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time agent communication"""
    await websocket.accept()
    print("✅ Client connected")
    
    # Create one orchestrator instance per connection (maintains conversation state)
    orchestrator = OrchestratorAgent(websocket)
    
    try:
        while True:
            # Receive message from client
            data = await websocket.receive_text()
            message_data = json.loads(data)
            user_request = message_data.get("message", "")
            
            if not user_request:
                continue
            
            # Execute workflow
            try:
                await orchestrator.execute_workflow(user_request)
            except Exception as e:
                error_msg = f"Workflow execution error: {str(e)}\n{traceback.format_exc()}"
                print(error_msg)
                await websocket.send_json({
                    "type": "error",
                    "content": f"Workflow error: {str(e)}"
                })
            
    except WebSocketDisconnect:
        print("❌ Client disconnected")
    except Exception as e:
        print(f"❌ WebSocket error: {e}\n{traceback.format_exc()}")
        try:
            await websocket.send_json({
                "type": "error",
                "content": f"Server error: {str(e)}"
            })
        except:
            pass
