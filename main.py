from fastapi import FastAPI, WebSocket
from services.websocket import WebSocketHandler
from config import settings
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

app = FastAPI(title="AI Coding Agent")
handler = WebSocketHandler()


@app.websocket("/ws/code-agent")
async def websocket_endpoint(websocket: WebSocket):
    await handler.handle_connection(websocket)


@app.get("/")
async def root():
    return {
        "message": "🤖 AI Coding Agent",
        "model": settings.nvidia_model,
        "endpoint": "/ws/code-agent",
        "status": "online"
    }


@app.get("/health")
async def health():
    return {"status": "healthy", "model": settings.nvidia_model}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        ws_ping_interval=settings.websocket_ping_interval,
        ws_ping_timeout=settings.websocket_ping_timeout,
        timeout_keep_alive=120,
        log_level="info"  # Enable logging
    )
