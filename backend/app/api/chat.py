# chat.py - Chat API endpoints
"""
Chat API endpoints for conversational interface.
"""

import logging
from fastapi import APIRouter, HTTPException, Depends
from typing import Dict, Any, Optional

from ...services.chat_orchestrator import chat_orchestrator
from ...models.chat import ChatRequest, ChatResponse, ChatError
from ...core.llm_exceptions import LLMProviderError

logger = logging.getLogger(__name__)

# Create router
router = APIRouter(prefix="/api/chat", tags=["Chat"])

@router.post("/", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Process user chat message and return AI response.
    
    Args:
        request: Chat request with message and optional user context
        
    Returns:
        ChatResponse with answer, intent, route_hint, and facts
        
    Raises:
        400: Bad request (missing required fields)
        503: Service unavailable (LLM down)
        500: Internal server error
    """
    try:
        logger.info(f"Chat request received: '{request.message[:50]}...'")
        logger.info(f"Full Request: {request}")
        
        # Process chat request through orchestrator
        response = chat_orchestrator.route(
            message=request.message,
            user_context=request.user_context
        )
        
        logger.info(f"Chat response generated: intent={response.intent.category}, latency={response.latency_ms}ms")
        return response
        
    except ValueError as e:
        logger.warning(f"Validation error in chat request: {e}")
        raise HTTPException(
            status_code=400,
            detail=ChatError(
                error=str(e),
                error_type="validation_error",
                details={"message": request.message}
            ).model_dump()
        )
        
    except LLMProviderError as e:
        logger.error(f"LLM provider error in chat request: {e}")
        raise HTTPException(
            status_code=503,
            detail=ChatError(
                error="AI service is currently unavailable. Please try again later.",
                error_type="llm_unavailable",
                details={"provider_error": str(e)}
            ).model_dump()
        )
        
    except Exception as e:
        logger.error(f"Unexpected error in chat request: {e}")
        raise HTTPException(
            status_code=500,
            detail=ChatError(
                error="An unexpected error occurred. Please try again later.",
                error_type="internal_error",
                details={"error": str(e)}
            ).model_dump()
        )

@router.post("/classify")
async def classify_intent(request: ChatRequest):
    """
    Classify user message intent (debug endpoint).
    
    Args:
        request: Chat request with message
        
    Returns:
        Intent classification result
    """
    try:
        logger.info(f"Intent classification request: '{request.message[:50]}...'")
        
        # Use intent service directly for classification
        intent = chat_orchestrator.intent_service.classify(request.message)
        
        return {
            "intent": intent,
            "message": request.message
        }
        
    except Exception as e:
        logger.error(f"Error in intent classification: {e}")
        raise HTTPException(
            status_code=500,
            detail=ChatError(
                error="Intent classification failed",
                error_type="classification_error",
                details={"error": str(e)}
            ).model_dump()
        )
