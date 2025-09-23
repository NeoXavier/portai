# test_chat_api.py - API tests for chat endpoints
"""
API tests for /classify and /chat endpoints.
Tests 200 responses with expected fields and provider down scenarios.
"""

import pytest
import json
from unittest.mock import Mock, patch, AsyncMock
from fastapi.testclient import TestClient
from httpx import Response

from backend.app.main import app
from backend.models.chat import ChatResponse
from backend.models.intent import IntentCategory, IntentResult


class TestChatAPI:
    """Test suite for chat API endpoints"""
    
    @pytest.fixture
    def client(self):
        """Create test client"""
        return TestClient(app)
    
    @pytest.fixture
    def mock_chat_orchestrator(self):
        """Mock chat orchestrator"""
        with patch('backend.app.api.chat.chat_orchestrator') as mock:
            yield mock
    
    @pytest.fixture
    def mock_chat_response(self):
        """Mock successful chat response"""
        return ChatResponse(
            answer="AAPL is currently trading at $150.00, up $2.50 (1.67%) with volume of 1,000,000 shares.",
            intent=IntentResult(
                category=IntentCategory.FETCH_STOCK_PRICE,
                confidence=0.95,
                tickers=["AAPL"]
            ),
            route_hint="/fetch/price/AAPL",
            facts="Stock price for AAPL: Current price: $150.00, Change: +2.50 (+1.67%), Volume: 1,000,000",
            latency_ms=1250
        )

    def test_chat_endpoint_success(self, client, mock_chat_orchestrator, mock_chat_response):
        """Test successful chat request returns 200 with expected fields"""
        # Setup mock
        mock_chat_orchestrator.route.return_value = mock_chat_response
        
        # Test request
        response = client.post(
            "/api/chat",
            json={
                "message": "What is the price of AAPL?",
                "user_context": {"user_id": "test_user"}
            }
        )
        
        # Verify response
        assert response.status_code == 200
        
        data = response.json()
        assert "answer" in data
        assert "intent" in data
        assert "route_hint" in data
        assert "facts" in data
        assert "latency_ms" in data
        assert "timestamp" in data
        
        # Verify specific values
        assert data["answer"] == "AAPL is currently trading at $150.00, up $2.50 (1.67%) with volume of 1,000,000 shares."
        assert data["intent"]["category"] == "FETCH_STOCK_PRICE"
        assert data["intent"]["confidence"] == 0.95
        assert data["intent"]["tickers"] == ["AAPL"]
        assert data["route_hint"] == "/fetch/price/AAPL"
        assert "AAPL" in data["facts"]
        assert data["latency_ms"] == 1250
        
        # Verify orchestrator was called
        mock_chat_orchestrator.route.assert_called_once_with(
            message="What is the price of AAPL?",
            user_context={"user_id": "test_user"}
        )

    def test_chat_endpoint_without_user_context(self, client, mock_chat_orchestrator, mock_chat_response):
        """Test chat request without user context"""
        # Setup mock
        mock_chat_orchestrator.route.return_value = mock_chat_response
        
        # Test request
        response = client.post(
            "/api/chat",
            json={"message": "What is the price of AAPL?"}
        )
        
        # Verify response
        assert response.status_code == 200
        
        # Verify orchestrator was called without user context
        mock_chat_orchestrator.route.assert_called_once_with(
            message="What is the price of AAPL?",
            user_context=None
        )

    def test_chat_endpoint_missing_message(self, client):
        """Test chat request with missing message returns 422"""
        response = client.post(
            "/api/chat",
            json={"user_context": {"user_id": "test_user"}}
        )
        
        assert response.status_code == 422

    def test_chat_endpoint_empty_message(self, client):
        """Test chat request with empty message returns 422"""
        response = client.post(
            "/api/chat",
            json={"message": ""}
        )
        
        assert response.status_code == 422

    def test_chat_endpoint_validation_error(self, client, mock_chat_orchestrator):
        """Test chat request with validation error returns 400"""
        # Setup mock to raise ValueError
        mock_chat_orchestrator.route.side_effect = ValueError("user_id required for USER_PORTFOLIO")
        
        response = client.post(
            "/api/chat",
            json={"message": "Show my portfolio"}
        )
        
        assert response.status_code == 400
        
        data = response.json()
        assert "detail" in data
        assert data["detail"]["error"] == "user_id required for USER_PORTFOLIO"
        assert data["detail"]["error_type"] == "validation_error"

    def test_chat_endpoint_llm_provider_error(self, client, mock_chat_orchestrator):
        """Test chat request with LLM provider error returns 503"""
        # Setup mock to raise LLMProviderError
        from backend.core.llm_exceptions import LLMProviderError
        mock_chat_orchestrator.route.side_effect = LLMProviderError("LLM service unavailable")
        
        response = client.post(
            "/api/chat",
            json={"message": "What is the price of AAPL?"}
        )
        
        assert response.status_code == 503
        
        data = response.json()
        assert "detail" in data
        assert "AI service is currently unavailable" in data["detail"]["error"]
        assert data["detail"]["error_type"] == "llm_unavailable"

    def test_chat_endpoint_unexpected_error(self, client, mock_chat_orchestrator):
        """Test chat request with unexpected error returns 500"""
        # Setup mock to raise unexpected error
        mock_chat_orchestrator.route.side_effect = Exception("Unexpected error")
        
        response = client.post(
            "/api/chat",
            json={"message": "What is the price of AAPL?"}
        )
        
        assert response.status_code == 500
        
        data = response.json()
        assert "detail" in data
        assert "An unexpected error occurred" in data["detail"]["error"]
        assert data["detail"]["error_type"] == "internal_error"

    def test_classify_endpoint_success(self, client, mock_chat_orchestrator):
        """Test successful classify request returns 200 with expected fields"""
        # Setup mock intent result
        mock_intent = IntentResult(
            category=IntentCategory.FETCH_STOCK_PRICE,
            confidence=0.95,
            tickers=["AAPL"]
        )
        mock_chat_orchestrator.intent_service.classify.return_value = mock_intent
        
        # Test request
        response = client.post(
            "/api/chat/classify",
            json={"message": "What is the price of AAPL?"}
        )
        
        # Verify response
        assert response.status_code == 200
        
        data = response.json()
        assert "intent" in data
        assert "message" in data
        
        # Verify intent structure
        intent = data["intent"]
        assert intent["category"] == "FETCH_STOCK_PRICE"
        assert intent["confidence"] == 0.95
        assert intent["tickers"] == ["AAPL"]
        
        assert data["message"] == "What is the price of AAPL?"
        
        # Verify intent service was called
        mock_chat_orchestrator.intent_service.classify.assert_called_once_with("What is the price of AAPL?")

    def test_classify_endpoint_missing_message(self, client):
        """Test classify request with missing message returns 422"""
        response = client.post(
            "/api/chat/classify",
            json={}
        )
        
        assert response.status_code == 422

    def test_classify_endpoint_error(self, client, mock_chat_orchestrator):
        """Test classify request with error returns 500"""
        # Setup mock to raise error
        mock_chat_orchestrator.intent_service.classify.side_effect = Exception("Classification failed")
        
        response = client.post(
            "/api/chat/classify",
            json={"message": "What is the price of AAPL?"}
        )
        
        assert response.status_code == 500
        
        data = response.json()
        assert "detail" in data
        assert "Intent classification failed" in data["detail"]["error"]
        assert data["detail"]["error_type"] == "classification_error"

    def test_chat_endpoint_large_message(self, client, mock_chat_orchestrator, mock_chat_response):
        """Test chat request with large message"""
        # Setup mock
        mock_chat_orchestrator.route.return_value = mock_chat_response
        
        # Create large message (should be within limit)
        large_message = "What is the price of AAPL? " * 50  # ~1250 characters
        
        response = client.post(
            "/api/chat",
            json={"message": large_message}
        )
        
        assert response.status_code == 200
        
        # Verify orchestrator was called with large message
        mock_chat_orchestrator.route.assert_called_once()

    def test_chat_endpoint_message_too_large(self, client):
        """Test chat request with message exceeding limit returns 422"""
        # Create message exceeding 1000 character limit
        too_large_message = "What is the price of AAPL? " * 100  # ~2500 characters
        
        response = client.post(
            "/api/chat",
            json={"message": too_large_message}
        )
        
        assert response.status_code == 422

    def test_chat_endpoint_content_type_validation(self, client):
        """Test chat request with invalid content type"""
        response = client.post(
            "/api/chat",
            data="invalid json",
            headers={"Content-Type": "text/plain"}
        )
        
        assert response.status_code == 422

    def test_chat_endpoint_json_validation(self, client):
        """Test chat request with invalid JSON"""
        response = client.post(
            "/api/chat",
            data='{"message": "test", "invalid_field": }',  # Invalid JSON
            headers={"Content-Type": "application/json"}
        )
        
        assert response.status_code == 422

    def test_chat_endpoint_cors_headers(self, client, mock_chat_orchestrator, mock_chat_response):
        """Test that CORS headers are present in response"""
        # Setup mock
        mock_chat_orchestrator.route.return_value = mock_chat_response
        
        response = client.post(
            "/api/chat",
            json={"message": "What is the price of AAPL?"},
            headers={"Origin": "http://localhost:3000"}
        )
        
        assert response.status_code == 200
        
        # Verify CORS headers are present
        assert "access-control-allow-origin" in response.headers

    def test_chat_endpoint_response_format_consistency(self, client, mock_chat_orchestrator):
        """Test that response format is consistent across different intents"""
        # Setup different mock responses
        test_cases = [
            IntentCategory.FETCH_STOCK_PRICE,
            IntentCategory.FETCH_NEWS,
            IntentCategory.USER_PORTFOLIO,
            IntentCategory.STOCK_RECOMMENDATION,
            IntentCategory.SHORTLIST
        ]
        
        for category in test_cases:
            mock_response = ChatResponse(
                answer=f"Response for {category.value}",
                intent=IntentResult(category=category, confidence=0.9),
                route_hint=f"/test/{category.value}",
                facts=f"Facts for {category.value}",
                latency_ms=1000
            )
            mock_chat_orchestrator.route.return_value = mock_response
            
            response = client.post(
                "/api/chat",
                json={"message": f"Test message for {category.value}"}
            )
            
            assert response.status_code == 200
            
            data = response.json()
            # Verify all required fields are present
            required_fields = ["answer", "intent", "route_hint", "facts", "latency_ms", "timestamp"]
            for field in required_fields:
                assert field in data, f"Field {field} missing for {category.value}"
            
            # Verify intent structure
            assert "category" in data["intent"]
            assert "confidence" in data["intent"]
            assert data["intent"]["category"] == category.value

    def test_chat_endpoint_timestamp_format(self, client, mock_chat_orchestrator, mock_chat_response):
        """Test that timestamp is in correct format"""
        # Setup mock
        mock_chat_orchestrator.route.return_value = mock_chat_response
        
        response = client.post(
            "/api/chat",
            json={"message": "What is the price of AAPL?"}
        )
        
        assert response.status_code == 200
        
        data = response.json()
        timestamp = data["timestamp"]
        
        # Verify timestamp is ISO format
        assert isinstance(timestamp, str)
        assert "T" in timestamp  # ISO format contains T
        assert timestamp.endswith("Z") or "+" in timestamp  # UTC timezone indicator
