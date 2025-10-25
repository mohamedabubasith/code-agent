#!/usr/bin/env python3
"""
Simple script to run the AI Coding Agent API
"""

import uvicorn
from src.core.config import get_settings

if __name__ == "__main__":
    settings = get_settings()
    
    print(f"""
╔════════════════════════════════════════╗
║   AI Coding Agent API                  ║
║   Powered by NVIDIA Models             ║
╚════════════════════════════════════════╝

Server starting on http://{settings.API_HOST}:{settings.API_PORT}
WebSocket endpoint: ws://{settings.API_HOST}:{settings.API_PORT}/ws/{{session_id}}

Press CTRL+C to stop
""")
    
    uvicorn.run(
        "main:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=True,
        log_level=settings.LOG_LEVEL.lower()
    )
