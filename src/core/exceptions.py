class CodingAgentException(Exception):
    """Base exception for coding agent"""
    pass

class PlanningError(CodingAgentException):
    """Error during planning phase"""
    pass

class CodeGenerationError(CodingAgentException):
    """Error during code generation"""
    pass

class CodeExecutionError(CodingAgentException):
    """Error during code execution"""
    pass

class ValidationError(CodingAgentException):
    """Error during validation"""
    pass

class LLMAPIError(CodingAgentException):
    """Error calling LLM API"""
    pass

class FileOperationError(CodingAgentException):
    """Error during file operations"""
    pass

class WebSocketError(CodingAgentException):
    """Error with WebSocket communication"""
    pass

class TaskCancelledException(CodingAgentException):
    """Task was cancelled by user"""
    pass
