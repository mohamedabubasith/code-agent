import uuid
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from src.websocket.connection_manager import manager
from src.core.config import get_settings
from src.core.logging_config import setup_logging, get_logger
from src.websocket.message_handler import get_message_handler

# Setup logging
setup_logging()
logger = get_logger(__name__)

# Get settings
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager"""
    logger.info("Starting AI Coding Agent API")
    yield
    logger.info("Shutting down AI Coding Agent API")


# Create FastAPI app
app = FastAPI(
    title="AI Coding Agent API",
    description="WebSocket-based AI coding agent with NVIDIA models",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.API_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "AI Coding Agent API",
        "version": "1.0.0",
        "websocket_endpoint": "/ws/{session_id}",
        "health_check": "/health"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "connections": manager.get_connection_count(),
        "api_configured": bool(settings.NVIDIA_API_KEY)
    }


@app.websocket("/ws/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str):
    """
    Main WebSocket endpoint for real-time agent communication
    """
    # Get message handler
    msg_handler = get_message_handler(manager)
    
    await manager.connect(websocket, session_id)
    
    try:
        while True:
            # Receive message from client
            data = await manager.receive_message(session_id)
            
            if data is None:
                break
            
            # Handle message
            await msg_handler.handle_message(session_id, data)
    
    except WebSocketDisconnect:
        logger.info(f"Client disconnected: {session_id}")
    except Exception as e:
        logger.error(f"WebSocket error: {str(e)}")
    finally:
        msg_handler.cleanup_session(session_id)
        manager.disconnect(session_id)


@app.post("/api/session")
async def create_session():
    """Create a new session ID for WebSocket connection"""
    session_id = str(uuid.uuid4())
    return {"session_id": session_id}


@app.get("/api/sessions/active")
async def get_active_sessions():
    """Get list of active sessions"""
    return {
        "count": manager.get_connection_count(),
        "sessions": list(manager.active_connections.keys())
    }


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "main:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=True,
        log_level=settings.LOG_LEVEL.lower()
    )
