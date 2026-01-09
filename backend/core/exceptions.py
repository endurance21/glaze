"""Custom exceptions for the application."""
from typing import Optional


class GlazeException(Exception):
    """Base exception for Glaze application."""
    
    def __init__(self, message: str, code: Optional[str] = None, details: Optional[dict] = None):
        self.message = message
        self.code = code or "UNKNOWN_ERROR"
        self.details = details or {}
        super().__init__(self.message)


class ValidationError(GlazeException):
    """Validation error."""
    
    def __init__(self, message: str, details: Optional[dict] = None):
        super().__init__(message, code="VALIDATION_ERROR", details=details)


class DocumentProcessingError(GlazeException):
    """Error processing document."""
    
    def __init__(self, message: str, details: Optional[dict] = None):
        super().__init__(message, code="DOCUMENT_PROCESSING_ERROR", details=details)


class VectorStoreError(GlazeException):
    """Error with vector store operations."""
    
    def __init__(self, message: str, details: Optional[dict] = None):
        super().__init__(message, code="VECTOR_STORE_ERROR", details=details)


class LLMError(GlazeException):
    """Error with LLM operations."""
    
    def __init__(self, message: str, details: Optional[dict] = None):
        super().__init__(message, code="LLM_ERROR", details=details)


class RetrievalError(GlazeException):
    """Error during retrieval."""
    
    def __init__(self, message: str, details: Optional[dict] = None):
        super().__init__(message, code="RETRIEVAL_ERROR", details=details)


class RateLimitError(GlazeException):
    """Rate limit exceeded."""
    
    def __init__(self, message: str = "Rate limit exceeded", details: Optional[dict] = None):
        super().__init__(message, code="RATE_LIMIT_ERROR", details=details)





