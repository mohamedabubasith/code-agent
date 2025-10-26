import asyncio
import websockets
import json


async def test_project_creation():
    """Test creating a new project from scratch"""
    uri = "ws://localhost:8000/ws/code-agent"
    
    try:
        async with websockets.connect(
            uri,
            ping_interval=20,
            ping_timeout=60,
            close_timeout=10
        ) as websocket:
            print("✅ Connected to server\n")
            
            # Create project request
            request = {
                "request": "Create a FastAPI REST API with user authentication, CRUD operations for tasks, and SQLite database",
                "create_project": True,
                "mode": "create"
            }
            print(f"📤 Sending: {request['request']}\n")
            await websocket.send(json.dumps(request))
            
            socket_id = None
            project_path = None
            
            while True:
                try:
                    response = await asyncio.wait_for(websocket.recv(), timeout=10.0)
                    data = json.loads(response)
                    
                    stage = data.get('stage', 'unknown')
                    status = data.get('status', '')
                    message = data.get('message', '')
                    
                    print(f"{'='*60}")
                    print(f"📍 Stage: {stage.upper()}")
                    if status:
                        print(f"   Status: {status}")
                    if message:
                        print(f"   Message: {message}")
                    print(f"{'='*60}\n")
                    
                    if "socket_id" in data:
                        socket_id = data["socket_id"]
                        print(f"🔑 Socket ID: {socket_id}\n")
                    
                    if "data" in data:
                        if "count" in data["data"]:
                            print(f"   📁 Files: {data['data']['count']}")
                        if "project_path" in data["data"]:
                            project_path = data["data"]["project_path"]
                            print(f"   🎯 Path: {project_path}")
                    
                    if stage == "done":
                        print("\n🎉 SUCCESS: Project created!")
                        return socket_id, project_path
                    
                    if stage == "error":
                        print(f"\n❌ ERROR: {message}")
                        return None, None
                
                except asyncio.TimeoutError:
                    print("⏳ Waiting...")
                    continue
    
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return None, None


async def test_code_refinement(socket_id: str):
    """Test refining existing code"""
    uri = "ws://localhost:8000/ws/code-agent"
    
    if not socket_id:
        print("❌ Cannot test refinement without socket_id")
        return False
    
    try:
        async with websockets.connect(
            uri,
            ping_interval=20,
            ping_timeout=60,
            close_timeout=10
        ) as websocket:
            print("\n" + "="*60)
            print("🔧 Testing Code Refinement")
            print("="*60)
            print("✅ Connected to server\n")
            
            # Refinement request
            request = {
                "request": "Add input validation and better error messages to the main.py file",
                "create_project": False,
                "mode": "refine",
                "target_file": "src/main.py"
            }
            print(f"📤 Refinement request: {request['request']}")
            print(f"🎯 Target file: {request['target_file']}\n")
            await websocket.send(json.dumps(request))
            
            while True:
                try:
                    response = await asyncio.wait_for(websocket.recv(), timeout=10.0)
                    data = json.loads(response)
                    
                    stage = data.get('stage', 'unknown')
                    status = data.get('status', '')
                    message = data.get('message', '')
                    
                    print(f"{'='*60}")
                    print(f"📍 Stage: {stage.upper()}")
                    if status:
                        print(f"   Status: {status}")
                    if message:
                        print(f"   Message: {message}")
                    print(f"{'='*60}\n")
                    
                    if stage == "refinement" and status == "completed":
                        if "data" in data and "content" in data["data"]:
                            print(f"✅ File refined!")
                            print(f"📝 Updated content length: {len(data['data']['content'])} chars\n")
                    
                    if stage == "done":
                        print("\n🎉 SUCCESS: Code refined!")
                        return True
                    
                    if stage == "error":
                        print(f"\n❌ ERROR: {message}")
                        return False
                
                except asyncio.TimeoutError:
                    print("⏳ Waiting...")
                    continue
    
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_add_feature(socket_id: str):
    """Test adding a new feature to existing project"""
    uri = "ws://localhost:8000/ws/code-agent"
    
    if not socket_id:
        print("❌ Cannot test feature addition without socket_id")
        return False
    
    try:
        async with websockets.connect(
            uri,
            ping_interval=20,
            ping_timeout=60,
            close_timeout=10
        ) as websocket:
            print("\n" + "="*60)
            print("✨ Testing Feature Addition")
            print("="*60)
            print("✅ Connected to server\n")
            
            # Feature addition request
            request = {
                "request": "Add password reset functionality with email notifications",
                "create_project": False,
                "mode": "modify"
            }
            print(f"📤 Feature request: {request['request']}\n")
            await websocket.send(json.dumps(request))
            
            while True:
                try:
                    response = await asyncio.wait_for(websocket.recv(), timeout=10.0)
                    data = json.loads(response)
                    
                    stage = data.get('stage', 'unknown')
                    status = data.get('status', '')
                    message = data.get('message', '')
                    
                    print(f"{'='*60}")
                    print(f"📍 Stage: {stage.upper()}")
                    if status:
                        print(f"   Status: {status}")
                    if message:
                        print(f"   Message: {message}")
                    print(f"{'='*60}\n")
                    
                    if stage == "modification" and status == "completed":
                        if "data" in data:
                            if "files_modified" in data["data"]:
                                print(f"✅ Files modified: {data['data']['files_modified']}")
                            if "paths" in data["data"]:
                                print(f"📁 Modified files:")
                                for path in data["data"]["paths"]:
                                    print(f"   - {path}")
                                print()
                    
                    if stage == "done":
                        print("\n🎉 SUCCESS: Feature added!")
                        return True
                    
                    if stage == "error":
                        print(f"\n❌ ERROR: {message}")
                        return False
                
                except asyncio.TimeoutError:
                    print("⏳ Waiting...")
                    continue
    
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_simple_code_generation():
    """Test simple code generation without project structure"""
    uri = "ws://localhost:8000/ws/code-agent"
    
    try:
        async with websockets.connect(
            uri,
            ping_interval=20,
            ping_timeout=60
        ) as websocket:
            print("\n" + "="*60)
            print("💻 Testing Simple Code Generation")
            print("="*60)
            print("✅ Connected to server\n")
            
            request = {
                "request": "Create a Python function to validate email addresses using regex",
                "create_project": False,
                "mode": "create"
            }
            print(f"📤 Request: {request['request']}\n")
            await websocket.send(json.dumps(request))
            
            while True:
                try:
                    response = await asyncio.wait_for(websocket.recv(), timeout=10.0)
                    data = json.loads(response)
                    
                    stage = data.get('stage')
                    
                    if stage == "code_generation" and data.get("status") == "completed":
                        if "data" in data and "code" in data["data"]:
                            print(f"{'='*60}")
                            print("📝 Generated Code:")
                            print(f"{'='*60}")
                            print(data['data']['code'])
                            print(f"{'='*60}\n")
                    
                    if stage == "done":
                        if "data" in data and "output" in data["data"]:
                            print(f"{'='*60}")
                            print("✅ Execution Output:")
                            print(f"{'='*60}")
                            print(data['data']['output'])
                            print(f"{'='*60}\n")
                        print("🎉 SUCCESS: Code generated and executed!")
                        return True
                    
                    if stage == "error":
                        print(f"❌ ERROR: {data.get('message')}")
                        return False
                
                except asyncio.TimeoutError:
                    print("⏳ Processing...")
                    continue
    
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


async def run_all_tests():
    """Run all tests in sequence"""
    print("\n" + "="*60)
    print("🚀 AI Coding Agent - Complete Test Suite")
    print("="*60 + "\n")
    
    results = {}
    
    # Test 1: Project Creation
    print("📦 Test 1: Project Creation")
    print("-" * 60)
    socket_id, project_path = await test_project_creation()
    results['project_creation'] = socket_id is not None
    
    if socket_id:
        # Wait a bit for context to be saved
        await asyncio.sleep(2)
        
        # Test 2: Code Refinement
        print("\n🔧 Test 2: Code Refinement")
        print("-" * 60)
        results['refinement'] = await test_code_refinement(socket_id)
        
        await asyncio.sleep(2)
        
        # Test 3: Feature Addition
        print("\n✨ Test 3: Feature Addition")
        print("-" * 60)
        results['feature_addition'] = await test_add_feature(socket_id)
    else:
        results['refinement'] = False
        results['feature_addition'] = False
    
    # Test 4: Simple Code Generation
    print("\n💻 Test 4: Simple Code Generation")
    print("-" * 60)
    results['simple_code'] = await test_simple_code_generation()
    
    # Summary
    print("\n" + "="*60)
    print("📊 Test Results Summary")
    print("="*60)
    
    for test_name, passed in results.items():
        status = "✅ PASSED" if passed else "❌ FAILED"
        print(f"{test_name.replace('_', ' ').title()}: {status}")
    
    total = len(results)
    passed = sum(results.values())
    print(f"\nTotal: {passed}/{total} tests passed")
    print("="*60 + "\n")


async def interactive_menu():
    """Interactive test menu"""
    print("\n" + "="*60)
    print("🤖 AI Coding Agent - Test Suite")
    print("="*60 + "\n")
    
    print("Choose test to run:")
    print("1. Project Creation")
    print("2. Code Refinement (requires socket_id)")
    print("3. Feature Addition (requires socket_id)")
    print("4. Simple Code Generation")
    print("5. Run All Tests")
    print("6. Exit")
    
    choice = input("\nEnter choice (1-6): ").strip()
    
    if choice == "1":
        socket_id, project_path = await test_project_creation()
        if socket_id:
            print(f"\n💾 Save this Socket ID for refinement: {socket_id}")
    
    elif choice == "2":
        socket_id = input("Enter Socket ID: ").strip()
        await test_code_refinement(socket_id)
    
    elif choice == "3":
        socket_id = input("Enter Socket ID: ").strip()
        await test_add_feature(socket_id)
    
    elif choice == "4":
        await test_simple_code_generation()
    
    elif choice == "5":
        await run_all_tests()
    
    elif choice == "6":
        print("Goodbye! 👋")
        return
    
    else:
        print("Invalid choice!")


if __name__ == "__main__":
    asyncio.run(interactive_menu())
