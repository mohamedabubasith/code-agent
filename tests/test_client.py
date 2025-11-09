# tests/test_client.py
import asyncio
import websockets
import json

async def test_agent():
    uri = "ws://localhost:8000/ws/agent"
    
    try:
        async with websockets.connect(uri) as websocket:
            # Send request
            request = {
                "message": "Create a simple calculator with add and subtract functions"
            }
            print(f"Sending: {request['message']}")
            await websocket.send(json.dumps(request))
            
            # Receive responses with timeout
            try:
                while True:
                    response = await asyncio.wait_for(websocket.recv(), timeout=60.0)
                    data = json.loads(response)
                    print(f"[{data['type']}] {data['content']}")
                    
                    if data['type'] in ['complete', 'error']:
                        print("\n✅ Workflow finished!")
                        break
                        
            except asyncio.TimeoutError:
                print("\n⏱️ Timeout waiting for response")
            except websockets.exceptions.ConnectionClosed:
                print("\n⚠️ Connection closed by server")
                
    except Exception as e:
        print(f"\n❌ Error: {e}")

if __name__ == "__main__":
    asyncio.run(test_agent())
