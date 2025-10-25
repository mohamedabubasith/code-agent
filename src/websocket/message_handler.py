import asyncio
from typing import Optional, Dict, Any
from ..models.websocket_events import ClientMessage
from ..models.task_models import TaskRequest
from src.agents.orchestrator_agent import OrchestratorAgent
from ..core.logging_config import get_logger

logger = get_logger(__name__)


class MessageHandler:
    """
    Handles incoming WebSocket messages from clients
    Routes messages to appropriate handlers
    """
    
    def __init__(self, connection_manager):
        self.manager = connection_manager
        self.active_tasks: Dict[str, asyncio.Task] = {}
    
    async def handle_message(self, session_id: str, data: Dict[str, Any]):
        """
        Handle incoming message from client
        
        Args:
            session_id: Session identifier
            data: Message data from client
        """
        try:
            # Parse client message
            client_msg = ClientMessage(**data)
            
            logger.info(f"Handling message: {client_msg.action} from {session_id}")
            
            # Route to appropriate handler
            if client_msg.action == "start_task":
                await self._handle_start_task(session_id, client_msg.data or {})
            
            elif client_msg.action == "cancel":
                await self._handle_cancel(session_id)
            
            elif client_msg.action == "pause":
                await self._handle_pause(session_id)
            
            elif client_msg.action == "resume":
                await self._handle_resume(session_id)
            
            elif client_msg.action == "get_status":
                await self._handle_get_status(session_id)
            
            else:
                await self._handle_unknown_action(session_id, client_msg.action)
        
        except Exception as e:
            logger.error(f"Error handling message: {str(e)}", exc_info=True)
            await self.manager.send_json(session_id, {
                "error": str(e),
                "type": "message_handling_error"
            })
    
    async def _handle_start_task(self, session_id: str, data: Dict[str, Any]):
        """Handle start task action"""
        try:
            # Parse task request
            task = TaskRequest(**data)
            
            # Validate task
            if not task.validate_description():
                await self.manager.send_json(session_id, {
                    "error": "Task description is too short or empty",
                    "type": "validation_error"
                })
                return
            
            # Check if already running
            if session_id in self.active_tasks and not self.active_tasks[session_id].done():
                await self.manager.send_json(session_id, {
                    "error": "Task already running for this session",
                    "type": "task_already_running"
                })
                return
            
            # Create orchestrator
            orchestrator = OrchestratorAgent(session_id, self.manager)
            
            # Start task in background
            task_coroutine = orchestrator.execute_task(task)
            self.active_tasks[session_id] = asyncio.create_task(task_coroutine)
            
            logger.info(f"Task started for session: {session_id}")
        
        except Exception as e:
            logger.error(f"Error starting task: {str(e)}")
            await self.manager.send_json(session_id, {
                "error": str(e),
                "type": "task_start_error"
            })
    
    async def _handle_cancel(self, session_id: str):
        """Handle cancel action"""
        try:
            # Request cancellation
            self.manager.request_cancel(session_id)
            
            # Cancel background task if exists
            if session_id in self.active_tasks:
                task = self.active_tasks[session_id]
                if not task.done():
                    task.cancel()
                    del self.active_tasks[session_id]
            
            await self.manager.send_json(session_id, {
                "action": "cancel_confirmed",
                "message": "Task cancellation requested"
            })
            
            logger.info(f"Task cancelled for session: {session_id}")
        
        except Exception as e:
            logger.error(f"Error cancelling task: {str(e)}")
    
    async def _handle_pause(self, session_id: str):
        """Handle pause action (not implemented yet)"""
        await self.manager.send_json(session_id, {
            "action": "pause_response",
            "message": "Pause functionality not yet implemented"
        })
    
    async def _handle_resume(self, session_id: str):
        """Handle resume action (not implemented yet)"""
        await self.manager.send_json(session_id, {
            "action": "resume_response",
            "message": "Resume functionality not yet implemented"
        })
    
    async def _handle_get_status(self, session_id: str):
        """Handle get status action"""
        try:
            status = self.manager.get_task_status(session_id)
            is_running = session_id in self.active_tasks and not self.active_tasks[session_id].done()
            
            await self.manager.send_json(session_id, {
                "action": "status_response",
                "status": status,
                "is_running": is_running,
                "session_id": session_id
            })
        
        except Exception as e:
            logger.error(f"Error getting status: {str(e)}")
    
    async def _handle_unknown_action(self, session_id: str, action: str):
        """Handle unknown action"""
        await self.manager.send_json(session_id, {
            "error": f"Unknown action: {action}",
            "type": "unknown_action"
        })
        logger.warning(f"Unknown action received: {action}")
    
    def cleanup_session(self, session_id: str):
        """Clean up session resources"""
        if session_id in self.active_tasks:
            task = self.active_tasks[session_id]
            if not task.done():
                task.cancel()
            del self.active_tasks[session_id]
        
        logger.info(f"Session cleaned up: {session_id}")


# Global message handler instance
handler = MessageHandler(None)  # Will be initialized with connection manager


def get_message_handler(connection_manager):
    """Get or create message handler instance"""
    global handler
    if handler.manager is None:
        handler.manager = connection_manager
    return handler
