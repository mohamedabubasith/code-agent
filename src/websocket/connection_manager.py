import asyncio
import json
from typing import Dict, Optional, Set, Any
from fastapi import WebSocket, WebSocketDisconnect
from datetime import datetime

from src.models.websocket_events import WSMessage, WSEventType
from src.core.logging_config import get_logger

logger = get_logger(__name__)


class ConnectionManager:
    """
    Manages WebSocket connections for multiple clients
    Handles broadcasting, unicasting, and connection lifecycle
    """
    
    def __init__(self):
        # Active connections: session_id -> WebSocket
        self.active_connections: Dict[str, WebSocket] = {}
        
        # Connection metadata
        self.connection_info: Dict[str, Dict[str, Any]] = {}
        
        # Task cancellation events
        self.cancel_events: Dict[str, asyncio.Event] = {}
        
        # Task status
        self.task_status: Dict[str, str] = {}
        
        logger.info("Connection Manager initialized")
    
    async def connect(self, websocket: WebSocket, session_id: str):
        """Accept and register a new WebSocket connection"""
        await websocket.accept()
        
        self.active_connections[session_id] = websocket
        self.cancel_events[session_id] = asyncio.Event()
        self.task_status[session_id] = "connected"
        
        self.connection_info[session_id] = {
            "connected_at": datetime.now(),
            "client": str(websocket.client),
            "state": "connected"
        }
        
        # Send connection confirmation
        await self.send_message(
            session_id,
            WSMessage(
                event=WSEventType.CONNECTED,
                message="Connected to AI Coding Agent",
                data={"session_id": session_id}
            )
        )
        
        logger.info(f"Client connected: {session_id} from {websocket.client}")
    
    def disconnect(self, session_id: str):
        """Remove a connection"""
        if session_id in self.active_connections:
            del self.active_connections[session_id]
        
        if session_id in self.cancel_events:
            del self.cancel_events[session_id]
            
        if session_id in self.connection_info:
            del self.connection_info[session_id]
        
        if session_id in self.task_status:
            del self.task_status[session_id]
        
        logger.info(f"Client disconnected: {session_id}")
    
    async def send_message(self, session_id: str, message: WSMessage):
        """Send a message to a specific client"""
        if session_id in self.active_connections:
            try:
                websocket = self.active_connections[session_id]
                await websocket.send_text(message.to_json())
            except Exception as e:
                logger.error(f"Error sending to {session_id}: {e}")
                self.disconnect(session_id)
    
    async def send_json(self, session_id: str, data: dict):
        """Send raw JSON to a client"""
        if session_id in self.active_connections:
            try:
                websocket = self.active_connections[session_id]
                await websocket.send_json(data)
            except Exception as e:
                logger.error(f"Error sending JSON to {session_id}: {e}")
                self.disconnect(session_id)
    
    async def broadcast(self, message: WSMessage, exclude: Optional[Set[str]] = None):
        """Broadcast message to all connected clients"""
        exclude = exclude or set()
        
        disconnected = []
        
        for session_id, websocket in self.active_connections.items():
            if session_id not in exclude:
                try:
                    await websocket.send_text(message.to_json())
                except Exception as e:
                    logger.error(f"Error broadcasting to {session_id}: {e}")
                    disconnected.append(session_id)
        
        # Clean up disconnected clients
        for session_id in disconnected:
            self.disconnect(session_id)
    
    async def receive_message(self, session_id: str) -> Optional[dict]:
        """Receive a message from a client"""
        if session_id not in self.active_connections:
            return None
        
        try:
            websocket = self.active_connections[session_id]
            data = await websocket.receive_text()
            return json.loads(data)
        except WebSocketDisconnect:
            self.disconnect(session_id)
            return None
        except Exception as e:
            logger.error(f"Error receiving from {session_id}: {e}")
            return None
    
    def is_connected(self, session_id: str) -> bool:
        """Check if a session is connected"""
        return session_id in self.active_connections
    
    def get_connection_count(self) -> int:
        """Get total number of active connections"""
        return len(self.active_connections)
    
    async def emit_event(
        self, 
        session_id: str, 
        event_type: WSEventType, 
        message: str,
        data: Optional[Dict[str, Any]] = None
    ):
        """Convenience method to emit an event"""
        ws_message = WSMessage(
            event=event_type,
            message=message,
            data=data or {}
        )
        await self.send_message(session_id, ws_message)
    
    def request_cancel(self, session_id: str):
        """Request cancellation of ongoing task"""
        if session_id in self.cancel_events:
            self.cancel_events[session_id].set()
            self.task_status[session_id] = "cancelling"
            logger.info(f"Cancellation requested for: {session_id}")
    
    def is_cancelled(self, session_id: str) -> bool:
        """Check if cancellation was requested"""
        if session_id in self.cancel_events:
            return self.cancel_events[session_id].is_set()
        return False
    
    def clear_cancel(self, session_id: str):
        """Clear cancellation flag"""
        if session_id in self.cancel_events:
            self.cancel_events[session_id].clear()
    
    def set_task_status(self, session_id: str, status: str):
        """Set task status"""
        self.task_status[session_id] = status
    
    def get_task_status(self, session_id: str) -> Optional[str]:
        """Get task status"""
        return self.task_status.get(session_id)


# Global connection manager instance
manager = ConnectionManager()
