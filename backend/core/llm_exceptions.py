# llm_exceptions.py - LLM-specific exception classes
"""
Custom exception classes for LLM operations and error handling.
"""

class LLMProviderError(Exception):
    """Raised when LLM provider (Ollama) is unavailable or returns an error."""
    
    def __init__(self, message: str, provider: str = "ollama", status_code: int = None):
        self.message = message
        self.provider = provider
        self.status_code = status_code
        super().__init__(self.message)

class LLMTimeoutError(Exception):
    """Raised when LLM request times out."""
    
    def __init__(self, message: str, timeout_seconds: float = None):
        self.message = message
        self.timeout_seconds = timeout_seconds
        super().__init__(self.message)

class ClassificationFormatError(Exception):
    """Raised when LLM classification response is not valid JSON or missing required fields."""
    
    def __init__(self, message: str, raw_response: str = None):
        self.message = message
        self.raw_response = raw_response
        super().__init__(self.message)

class LLMValidationError(Exception):
    """Raised when LLM input validation fails."""
    
    def __init__(self, message: str, field: str = None):
        self.message = message
        self.field = field
        super().__init__(self.message)
