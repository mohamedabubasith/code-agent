import asyncio
import websockets
import json

async def test_websocket():
    uri = "ws://localhost:8000/ws/test-session-id"
    async with websockets.connect(uri) as websocket:
        # Send a coding task
        await websocket.send(json.dumps({
            "action": "start_task",
            "data": {
                "description": "Write a Python script to print Hello, World!",
                "language": "python"
            }
        }))
        print("Task sent! Awaiting streaming updates...\n")
        try:
            while True:
                msg = await websocket.recv()
                print(msg)
        except websockets.ConnectionClosed:
            print("Connection closed.")

if __name__ == "__main__":
    print("Test............")
    asyncio.run(test_websocket())
