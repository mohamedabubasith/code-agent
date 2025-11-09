from fastapi import WebSocket, WebSocketDisconnect
import json
import traceback
from src.agents.orchestrator import OrchestratorAgent
from src.config import settings

async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint with session management"""
    await websocket.accept()
    
    # Generate session ID for this connection
    session_id = settings.generate_session_id()
    print(f"✅ Client connected - Session: {session_id}")
    
    # Send session ID to client
    await websocket.send_json({
        "type": "session_init",
        "content": f"Session started: {session_id}",
        "data": {"session_id": session_id}
    })
    
    # Create orchestrator for this session
    orchestrator = OrchestratorAgent(websocket, session_id)
    
    try:
        while True:
            data = await websocket.receive_text()
            message_data = json.loads(data)
            user_request = message_data.get("message", "")
            
            if not user_request:
                continue
            
            try:
                await orchestrator.execute_workflow(user_request)
            except Exception as e:
                error_msg = f"Workflow error: {str(e)}\n{traceback.format_exc()}"
                print(error_msg)
                await websocket.send_json({
                    "type": "error",
                    "content": f"Error: {str(e)}"
                })
            
    except WebSocketDisconnect:
        print(f"❌ Client disconnected - Session: {session_id}")
    except Exception as e:
        print(f"❌ WebSocket error: {e}\n{traceback.format_exc()}")
