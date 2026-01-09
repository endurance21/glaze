"""Custom exceptions for the application."""
from typing import Optional


class GoboException(Exception):
    """Base exception for Gobo application."""
    
    def __init__(self, message: str, code: Optional[str] = None, details: Optional[dict] = None):
        self.message = message
        self.code = code or "UNKNOWN_ERROR"
        self.details = details or {}
        super().__init__(self.message)


class ValidationError(GoboException):
    """Validation error."""
    
    def __init__(self, message: str, details: Optional[dict] = None):
        super().__init__(message, code="VALIDATION_ERROR", details=details)


class DocumentProcessingError(GoboException):
    """Error processing document."""
    
    def __init__(self, message: str, details: Optional[dict] = None):
        super().__init__(message, code="DOCUMENT_PROCESSING_ERROR", details=details)


class VectorStoreError(GoboException):
    """Error with vector store operations."""
    
    def __init__(self, message: str, details: Optional[dict] = None):
        super().__init__(message, code="VECTOR_STORE_ERROR", details=details)


class LLMError(GoboException):
    """Error with LLM operations."""
    
    def __init__(self, message: str, details: Optional[dict] = None):
        super().__init__(message, code="LLM_ERROR", details=details)


class RetrievalError(GoboException):
    """Error during retrieval."""
    
    def __init__(self, message: str, details: Optional[dict] = None):
        super().__init__(message, code="RETRIEVAL_ERROR", details=details)


class RateLimitError(GoboException):
    """Rate limit exceeded."""
    
    def __init__(self, message: str = "Rate limit exceeded", details: Optional[dict] = None):
        super().__init__(message, code="RATE_LIMIT_ERROR", details=details)





