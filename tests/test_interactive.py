# tests/test_interactive.py
import asyncio
import websockets
import json

async def interactive_test():
    uri = "ws://localhost:8000/ws/agent"
    
    try:
        async with websockets.connect(uri) as websocket:
            print("🤖 Connected to Code Agent!")
            print("💡 You can now chat and make improvements to your code")
            print("Type 'exit' to quit\n")
            
            async def receive_messages():
                """Background task to receive messages"""
                try:
                    while True:
                        response = await websocket.recv()
                        data = json.loads(response)
                        print(f"[{data['type']}] {data['content']}")
                        
                        if data['type'] == 'complete':
                            print("\n✅ Ready for next request!\n")
                except websockets.exceptions.ConnectionClosed:
                    print("\n⚠️ Connection closed")
            
            # Start receiving messages in background
            receive_task = asyncio.create_task(receive_messages())
            
            # Main loop for user input
            while True:
                user_input = await asyncio.to_thread(input, "You: ")
                
                if user_input.lower() in ['exit', 'quit']:
                    print("👋 Goodbye!")
                    break
                
                if not user_input.strip():
                    continue
                
                # Send request
                await websocket.send(json.dumps({"message": user_input}))
            
            receive_task.cancel()
                
    except Exception as e:
        print(f"\n❌ Error: {e}")

if __name__ == "__main__":
    asyncio.run(interactive_test())
