from fastapi import WebSocket, WebSocketDisconnect
import json
import uuid
from config import settings
from models import (
    CodeGenerationRequest,
    WebSocketResponse,
    ConversationContext,
    FileStructure
)
from agents import (
    PlannerAgent,
    StructureGeneratorAgent,
    CodeGeneratorAgent,
    ErrorCorrectorAgent
)
from agents.refinement_agent import RefinementAgent
from services.file_service import FileService
from services.uv_service import UVService
from services.validation_service import ValidationService
from services.retry_service import RetryService
from services.context_service import ContextService

import logging

logger = logging.getLogger(__name__)


class WebSocketHandler:
    """Enhanced WebSocket handler with refinement and retry logic"""
    
    def __init__(self):
        self.planner = PlannerAgent()
        self.structure_generator = StructureGeneratorAgent()
        self.code_generator = CodeGeneratorAgent()
        self.error_corrector = ErrorCorrectorAgent()
        self.refinement_agent = RefinementAgent()
        self.file_service = FileService()
        self.uv_service = UVService()
        self.validation_service = ValidationService()
        self.retry_service = RetryService()
        self.context_service = ContextService()
        
        # In-memory cache for performance
        self.contexts_cache: dict[str, ConversationContext] = {}
    
    async def handle_connection(self, websocket: WebSocket):
        """Handle WebSocket connection"""
        await websocket.accept()
        socket_id = str(uuid.uuid4())
        
        try:
            while True:
                data = await websocket.receive_text()
                request_data = json.loads(data)
                request = CodeGenerationRequest(**request_data)
                
                await self.send(websocket, WebSocketResponse(
                    stage="initialized",
                    socket_id=socket_id,
                    message=f"Using {settings.nvidia_model}"
                ))
                
                if request.mode == "refine":
                    await self.handle_refinement(websocket, socket_id, request)
                elif request.mode == "modify":
                    await self.handle_modification(websocket, socket_id, request)
                elif request.create_project:
                    await self.handle_project(websocket, socket_id, request)
                else:
                    await self.handle_code(websocket, socket_id, request)
        
        except WebSocketDisconnect:
            logger.info(f"Client disconnected: {socket_id}")
        except Exception as e:
            logger.error(f"WebSocket error: {e}")
            import traceback
            traceback.print_exc()
            await self.send(websocket, WebSocketResponse(
                stage="error",
                message=str(e)
            ))
    
    async def handle_project(self, websocket: WebSocket, socket_id: str, request: CodeGenerationRequest):
        """Handle full project creation with validation and retry"""
        
        # Step 1: Planning
        await self.send(websocket, WebSocketResponse(
            stage="planning",
            status="in_progress",
            message="Creating project plan..."
        ))
        
        plan_result = await self.retry_service.retry_with_backoff(
            self.planner.execute,
            user_request=request.request
        )
        
        if not plan_result["success"]:
            await self.send(websocket, WebSocketResponse(
                stage="error",
                message=f"Planning failed after {plan_result['attempts']} attempts"
            ))
            return
        
        plan = plan_result["result"]
        
        # Validate plan
        if settings.strict_validation:
            validation = self.validation_service.validate_project_plan(plan)
            if not validation["valid"]:
                logger.warning(f"Plan validation warnings: {validation['errors']}")
        
        await self.send(websocket, WebSocketResponse(
            stage="planning",
            status="completed",
            data=plan.model_dump()
        ))
        
        # Step 2: Structure Generation
        await self.send(websocket, WebSocketResponse(
            stage="structure_generation",
            status="in_progress",
            message="Generating project structure..."
        ))
        
        try:
            files = await self.structure_generator.execute(plan, request.request)
            
            if not files or len(files) == 0:
                raise ValueError("No files generated")
            
            logger.info(f"Generated {len(files)} files")
            
            await self.send(websocket, WebSocketResponse(
                stage="structure_generation",
                status="completed",
                data={"count": len(files)}
            ))
            
        except Exception as e:
            logger.error(f"Structure generation failed: {e}")
            await self.send(websocket, WebSocketResponse(
                stage="error",
                message=f"Structure generation failed: {str(e)}"
            ))
            return
        
        # Step 3: Validation
        if settings.strict_validation:
            await self.send(websocket, WebSocketResponse(
                stage="validation",
                status="in_progress",
                message="Validating generated files..."
            ))
            
            validation = self.validation_service.validate_file_structure(files)
            if not validation["valid"]:
                await self.send(websocket, WebSocketResponse(
                    stage="validation_warning",
                    message="Some validation warnings",
                    data={"warnings": validation["errors"]}
                ))
            
            await self.send(websocket, WebSocketResponse(
                stage="validation",
                status="completed"
            ))
        
        # Step 4: File Creation
        await self.send(websocket, WebSocketResponse(
            stage="file_creation",
            status="in_progress",
            message="Creating project files..."
        ))
        
        base_path = f"{settings.generated_projects_dir}/{socket_id}/{plan.project_name}"
        result = self.file_service.create_project_structure(base_path, files)
        
        if result["status"] != "success":
            await self.send(websocket, WebSocketResponse(
                stage="error",
                message=f"File creation failed: {result.get('error')}"
            ))
            return
        
        await self.send(websocket, WebSocketResponse(
            stage="file_creation",
            status="completed",
            data={"files_created": len(result.get("files", []))}
        ))
        
        # Step 5: UV Initialization
        await self.send(websocket, WebSocketResponse(
            stage="uv_initialization",
            status="in_progress",
            message="Initializing UV project..."
        ))
        
        dependencies = plan.dependencies if isinstance(plan.dependencies, list) else []
        uv_result = self.uv_service.initialize_project(
            base_path,
            plan.project_name,
            dependencies
        )
        
        await self.send(websocket, WebSocketResponse(
            stage="uv_initialization",
            status="completed",
            data=uv_result
        ))

        # Add instructions message
        if "instructions" in uv_result:
            await self.send(websocket, WebSocketResponse(
                stage="instructions",
                message=uv_result["instructions"]
            ))
                
        # Step 6: Store context for refinement
        try:
            context = ConversationContext(
                project_name=plan.project_name,
                current_files=files,  # Make sure 'files' variable is available here
                conversation_history=[
                    {"role": "user", "content": request.request},
                    {"role": "assistant", "content": f"Created project with {len(files)} files"}
                ],
                iteration_count=0
            )
            
            # Save to disk - CRITICAL STEP
            save_success = self.context_service.save_context(socket_id, context)
            
            if save_success:
                logger.info(f"✅ Context saved successfully for socket_id: {socket_id}")
            else:
                logger.error(f"❌ Failed to save context for socket_id: {socket_id}")
            
            # Cache in memory
            self.contexts_cache[socket_id] = context
            
            # Verify it was saved
            if self.context_service.context_exists(socket_id):
                logger.info(f"✅ Context file verified for socket_id: {socket_id}")
            else:
                logger.error(f"❌ Context file NOT found for socket_id: {socket_id}")
        
        except Exception as e:
            logger.error(f"❌ Failed to create/save context: {e}")
            import traceback
            traceback.print_exc()
        # Final success message
        await self.send(websocket, WebSocketResponse(
            stage="done",
            socket_id=socket_id,
            message=f"✅ Project created successfully!\n\nLocation: {base_path}\n\nFiles: {len(result.get('files', []))}",
            data={
                "project_path": base_path,
                "files": len(result.get("files", [])),
                "project_name": plan.project_name
            }
        ))
    
    async def handle_refinement(self, websocket: WebSocket, socket_id: str, request: CodeGenerationRequest):
        """Handle iterative refinement of existing code"""
        
        logger.info(f"🔧 Starting refinement for socket_id: {socket_id}")
        logger.info(f"   Target file: {request.target_file}")
        
        # Load context from disk
        logger.info("Attempting to load context from disk...")
        context = self.context_service.load_context(socket_id)
            
        # Fallback to cache
        if not context:
            logger.info("Context not found on disk, checking cache...")
            if socket_id in self.contexts_cache:
                context = self.contexts_cache[socket_id]
                logger.info("✅ Found context in cache")
            else:
                logger.error(f"❌ Context not found in cache either")
                logger.info(f"   Available cached socket IDs: {list(self.contexts_cache.keys())}")
        
        if not context:
            error_msg = f"No project context found for socket_id: {socket_id}"
            logger.error(f"❌ {error_msg}")
            
            # Debug info
            import os
            socket_dir = f"{settings.generated_projects_dir}/{socket_id}"
            if os.path.exists(socket_dir):
                logger.info(f"   Socket directory exists: {socket_dir}")
                logger.info(f"   Contents: {os.listdir(socket_dir)}")
            else:
                logger.error(f"   Socket directory doesn't exist: {socket_dir}")
            
            await self.send(websocket, WebSocketResponse(
                stage="error",
                message=error_msg
            ))
            return
        
        if not request.target_file:
            await self.send(websocket, WebSocketResponse(
                stage="error",
                message="target_file is required for refinement mode"
            ))
            return
        
        await self.send(websocket, WebSocketResponse(
            stage="refinement",
            status="in_progress",
            message=f"Refining {request.target_file}..."
        ))
        
        # Add to conversation history
        context.conversation_history.append({
            "role": "user",
            "content": f"Refine {request.target_file}: {request.request}"
        })
        
        # Refine with retry
        refine_result = await self.retry_service.retry_with_backoff(
            self.refinement_agent.execute,
            target_file=request.target_file,
            modification_request=request.request,
            context=context
        )
        
        if not refine_result["success"]:
            await self.send(websocket, WebSocketResponse(
                stage="error",
                message=f"Refinement failed after {refine_result['attempts']} attempts"
            ))
            return
        
        refined_file = refine_result["result"]
        
        # Validate syntax if Python file
        if settings.validate_syntax and refined_file.path.endswith(".py"):
            validation = self.validation_service.validate_python_syntax(refined_file.content)
            if not validation["valid"]:
                await self.send(websocket, WebSocketResponse(
                    stage="validation_error",
                    message=f"Syntax validation failed: {validation['error']}"
                ))
                return
        
        # Update context
        file_updated = False
        for i, f in enumerate(context.current_files):
            if f.path == refined_file.path:
                context.current_files[i] = refined_file
                file_updated = True
                break
        
        if not file_updated:
            context.current_files.append(refined_file)
        
        context.iteration_count += 1
        context.conversation_history.append({
            "role": "assistant",
            "content": f"Refined {refined_file.path}"
        })
        
        # Save updated context
        self.context_service.save_context(socket_id, context)
        self.contexts_cache[socket_id] = context
        
        # Update file on disk
        base_path = f"{settings.generated_projects_dir}/{socket_id}/{context.project_name}"
        result = self.file_service.create_project_structure(base_path, [refined_file])
        
        await self.send(websocket, WebSocketResponse(
            stage="refinement",
            status="completed",
            data={
                "file": refined_file.path,
                "iteration": context.iteration_count,
                "content": refined_file.content
            }
        ))
        
        await self.send(websocket, WebSocketResponse(
            stage="done",
            socket_id=socket_id,
            message=f"✅ File refined successfully!"
        ))
    
    async def handle_modification(self, websocket: WebSocket, socket_id: str, request: CodeGenerationRequest):
        """Handle adding features or modifying multiple files"""
        
        # Load context
        context = self.context_service.load_context(socket_id)
        
        if not context and socket_id in self.contexts_cache:
            context = self.contexts_cache[socket_id]
        
        if not context:
            await self.send(websocket, WebSocketResponse(
                stage="error",
                message="No project context found"
            ))
            return
        
        await self.send(websocket, WebSocketResponse(
            stage="modification",
            status="in_progress",
            message="Adding feature..."
        ))
        
        # Add feature with retry
        modify_result = await self.retry_service.retry_with_backoff(
            self.refinement_agent.add_feature,
            feature_description=request.request,
            context=context
        )
        
        if not modify_result["success"]:
            await self.send(websocket, WebSocketResponse(
                stage="error",
                message=f"Modification failed after {modify_result['attempts']} attempts"
            ))
            return
        
        new_files = modify_result["result"]
        
        # Validate all Python files
        if settings.validate_syntax:
            for file in new_files:
                if file.path.endswith(".py"):
                    validation = self.validation_service.validate_python_syntax(file.content)
                    if not validation["valid"]:
                        await self.send(websocket, WebSocketResponse(
                            stage="validation_error",
                            message=f"{file.path}: {validation['error']}"
                        ))
                        return
        
        # Update or add files to context
        for new_file in new_files:
            existing = next((f for f in context.current_files if f.path == new_file.path), None)
            if existing:
                context.current_files.remove(existing)
            context.current_files.append(new_file)
        
        # Save updated context
        self.context_service.save_context(socket_id, context)
        self.contexts_cache[socket_id] = context
        
        # Write files
        base_path = f"{settings.generated_projects_dir}/{socket_id}/{context.project_name}"
        result = self.file_service.create_project_structure(base_path, new_files)
        
        await self.send(websocket, WebSocketResponse(
            stage="modification",
            status="completed",
            data={
                "files_modified": len(new_files),
                "paths": [f.path for f in new_files]
            }
        ))
        
        await self.send(websocket, WebSocketResponse(
            stage="done",
            socket_id=socket_id,
            message=f"✅ Feature added successfully!"
        ))
    
    async def handle_code(self, websocket: WebSocket, socket_id: str, request: CodeGenerationRequest):
        """Handle simple code generation with validation and retry"""
        
        await self.send(websocket, WebSocketResponse(
            stage="planning",
            status="in_progress"
        ))
        
        plan_result = await self.retry_service.retry_with_backoff(
            self.planner.execute,
            user_request=request.request
        )
        
        if not plan_result["success"]:
            await self.send(websocket, WebSocketResponse(
                stage="error",
                message="Planning failed"
            ))
            return
        
        plan = plan_result["result"]
        
        await self.send(websocket, WebSocketResponse(
            stage="planning",
            status="completed"
        ))
        
        await self.send(websocket, WebSocketResponse(
            stage="code_generation",
            status="in_progress"
        ))
        
        code_result = await self.retry_service.retry_with_backoff(
            self.code_generator.execute,
            plan=plan,
            file_path="main.py",
            user_request=request.request
        )
        
        if not code_result["success"]:
            await self.send(websocket, WebSocketResponse(
                stage="error",
                message="Code generation failed"
            ))
            return
        
        code = code_result["result"]
        
        # Validate syntax
        if settings.validate_syntax:
            validation = self.validation_service.validate_python_syntax(code)
            if not validation["valid"]:
                await self.send(websocket, WebSocketResponse(
                    stage="validation_error",
                    message=validation["error"]
                ))
                return
        
        await self.send(websocket, WebSocketResponse(
            stage="code_generation",
            status="completed",
            data={"code": code}
        ))
        
        # Execution with error correction
        for iteration in range(settings.max_iterations):
            await self.send(websocket, WebSocketResponse(
                stage="execution",
                status="in_progress",
                iteration=iteration + 1
            ))
            
            result = self.uv_service.execute_code(code)
            
            if result["status"] == "success":
                await self.send(websocket, WebSocketResponse(
                    stage="done",
                    socket_id=socket_id,
                    data={"code": code, "output": result["output"]}
                ))
                return
            
            await self.send(websocket, WebSocketResponse(
                stage="error_correction",
                status="in_progress",
                iteration=iteration + 1
            ))
            
            correction_result = await self.retry_service.retry_with_backoff(
                self.error_corrector.execute,
                code=code,
                error=result["error"],
                iteration=iteration + 1
            )
            
            if not correction_result["success"]:
                break
            
            code = correction_result["result"]
        
        await self.send(websocket, WebSocketResponse(
            stage="failed",
            message="Max iterations reached"
        ))
    
    async def send(self, websocket: WebSocket, response: WebSocketResponse):
        """Send WebSocket response"""
        await websocket.send_json(response.model_dump(exclude_none=True))
