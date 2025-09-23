# chat.py - Chat orchestration models
"""
Pydantic models for chat orchestration and responses.
"""

from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from datetime import datetime

from .intent import IntentResult

class ChatRequest(BaseModel):
    """Request model for chat endpoint."""
    message: str = Field(..., min_length=1, max_length=1000, description="User message")
    user_context: Optional[Dict[str, Any]] = Field(None, description="Optional user context")

class ChatResponse(BaseModel):
    """Response model for chat endpoint."""
    answer: str = Field(..., description="Generated answer")
    intent: IntentResult = Field(..., description="Classified intent")
    route_hint: str = Field(..., description="Suggested endpoint for this request")
    facts: Optional[str] = Field(None, description="Facts used to generate the answer")
    latency_ms: int = Field(..., description="Request latency in milliseconds")
    timestamp: datetime = Field(default_factory=datetime.now, description="Response timestamp")
    
class ChatError(BaseModel):
    """Error model for chat endpoint."""
    error: str = Field(..., description="Error message")
    error_type: str = Field(..., description="Error type")
    details: Optional[Dict[str, Any]] = Field(None, description="Additional error details")
    timestamp: datetime = Field(default_factory=datetime.now, description="Error timestamp")
