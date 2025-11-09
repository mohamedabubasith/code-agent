import os
from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from src.config import settings
from src.api.websocket import websocket_endpoint

# Initialize FastAPI app
app = FastAPI(title="Multi-Agent Code Generator", version="1.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Ensure generated projects folder exists
os.makedirs(settings.GENERATED_PROJECTS_FOLDER, exist_ok=True)

# Health check endpoint
@app.get("/")
async def root():
    return {
        "status": "running",
        "service": "Multi-Agent Code Generator",
        "version": "1.0.0"
    }

# WebSocket endpoint
@app.websocket("/ws/agent")
async def websocket_route(websocket: WebSocket):
    await websocket_endpoint(websocket)

# Run server when executed directly
if __name__ == "__main__":
    import uvicorn
    
    print("🚀 Starting Code Agent Server...")
    print("📁 Generated files will be saved to:", settings.GENERATED_PROJECTS_FOLDER)
    print("🌐 Server will be available at: http://localhost:8000")
    print("🔌 WebSocket endpoint: ws://localhost:8000/ws/agent")
    print("\n" + "="*50 + "\n")
    
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=False  # Disabled for stability
    )
