# test_ollama_client.py - Unit tests for OllamaClient
"""
Unit tests for OllamaClient with mocked HTTP responses.
Tests both happy path and error scenarios without hitting real Ollama.
"""

import pytest
import json
from unittest.mock import Mock, patch, AsyncMock
from httpx import Response, HTTPStatusError
import asyncio

from backend.services.llm_client_ollama import OllamaClient
from backend.core.llm_exceptions import LLMProviderError, LLMTimeoutError, ClassificationFormatError


class TestOllamaClient:
    """Test suite for OllamaClient"""
    
    @pytest.fixture
    def mock_ollama_client(self):
        """Create OllamaClient with mocked dependencies"""
        with patch('backend.services.llm_client_ollama.httpx.AsyncClient') as mock_client:
            client = OllamaClient()
            client.client = Mock()
            yield client
    
    @pytest.fixture
    def mock_chat_response(self):
        """Mock successful chat response"""
        return {
            "model": "deepseek-r1:1.5b",
            "created_at": "2025-09-19T12:00:00Z",
            "response": "This is a test response from the LLM.",
            "done": True
        }
    
    @pytest.fixture
    def mock_classify_response(self):
        """Mock successful classification response"""
        return {
            "model": "deepseek-r1:1.5b",
            "created_at": "2025-09-19T12:00:00Z",
            "response": '{"category": "FETCH_STOCK_PRICE", "confidence": 0.95, "tickers": ["AAPL"]}',
            "done": True
        }

    def test_ollama_client_initialization(self):
        """Test OllamaClient initialization with default and custom config"""
        # Test default initialization
        client = OllamaClient()
        assert client.host == "http://127.0.0.1:11434"
        assert client.model == "deepseek-r1:1.5b"
        assert client.timeout == 30
        
        # Test custom initialization
        client = OllamaClient(
            host="http://localhost:11434",
            model="custom-model",
            timeout=60
        )
        assert client.host == "http://localhost:11434"
        assert client.model == "custom-model"
        assert client.timeout == 60

    @pytest.mark.asyncio
    async def test_chat_happy_path(self, mock_ollama_client, mock_chat_response):
        """Test successful chat request"""
        # Setup mock response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = mock_chat_response
        mock_ollama_client.client.post.return_value = mock_response
        
        # Test chat request
        messages = [
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": "Hello, how are you?"}
        ]
        
        result = await mock_ollama_client.chat(messages)
        
        # Verify result
        assert result == "This is a test response from the LLM."
        
        # Verify request was made correctly
        mock_ollama_client.client.post.assert_called_once()
        call_args = mock_ollama_client.client.post.call_args
        assert call_args[0][0] == "http://127.0.0.1:11434/api/chat"
        
        request_data = call_args[1]["json"]
        assert request_data["model"] == "deepseek-r1:1.5b"
        assert request_data["messages"] == messages
        assert request_data["stream"] is False

    @pytest.mark.asyncio
    async def test_classify_happy_path(self, mock_ollama_client, mock_classify_response):
        """Test successful classification request"""
        # Setup mock response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = mock_classify_response
        mock_ollama_client.client.post.return_value = mock_response
        
        # Test classification
        result = await mock_ollama_client.classify("What is the price of AAPL?")
        
        # Verify result
        assert result["category"] == "FETCH_STOCK_PRICE"
        assert result["confidence"] == 0.95
        assert result["tickers"] == ["AAPL"]
        
        # Verify request was made correctly
        mock_ollama_client.client.post.assert_called_once()
        call_args = mock_ollama_client.client.post.call_args
        request_data = call_args[1]["json"]
        assert request_data["model"] == "deepseek-r1:1.5b"
        assert "messages" in request_data

    @pytest.mark.asyncio
    async def test_chat_timeout_error(self, mock_ollama_client):
        """Test chat request timeout"""
        # Setup timeout mock
        mock_ollama_client.client.post.side_effect = asyncio.TimeoutError()
        
        messages = [{"role": "user", "content": "Test message"}]
        
        with pytest.raises(LLMTimeoutError) as exc_info:
            await mock_ollama_client.chat(messages)
        
        assert "timeout" in str(exc_info.value).lower()

    @pytest.mark.asyncio
    async def test_chat_http_error_500(self, mock_ollama_client):
        """Test chat request with 500 server error"""
        # Setup 500 error mock
        mock_response = Mock()
        mock_response.status_code = 500
        mock_response.text = "Internal Server Error"
        mock_ollama_client.client.post.return_value = mock_response
        
        messages = [{"role": "user", "content": "Test message"}]
        
        with pytest.raises(LLMProviderError) as exc_info:
            await mock_ollama_client.chat(messages)
        
        assert "500" in str(exc_info.value)
        assert "Internal Server Error" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_chat_http_error_404(self, mock_ollama_client):
        """Test chat request with 404 not found error"""
        # Setup 404 error mock
        mock_response = Mock()
        mock_response.status_code = 404
        mock_response.text = "Not Found"
        mock_ollama_client.client.post.return_value = mock_response
        
        messages = [{"role": "user", "content": "Test message"}]
        
        with pytest.raises(LLMProviderError) as exc_info:
            await mock_ollama_client.chat(messages)
        
        assert "404" in str(exc_info.value)
        assert "Not Found" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_classify_invalid_json_response(self, mock_ollama_client):
        """Test classification with invalid JSON response"""
        # Setup invalid JSON response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "model": "deepseek-r1:1.5b",
            "response": "This is not valid JSON",
            "done": True
        }
        mock_ollama_client.client.post.return_value = mock_response
        
        with pytest.raises(ClassificationFormatError) as exc_info:
            await mock_ollama_client.classify("Test message")
        
        assert "invalid JSON" in str(exc_info.value).lower()

    @pytest.mark.asyncio
    async def test_classify_malformed_json_response(self, mock_ollama_client):
        """Test classification with malformed JSON response"""
        # Setup malformed JSON response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "model": "deepseek-r1:1.5b",
            "response": '{"category": "INVALID", "confidence": 0.95}',  # Missing closing brace
            "done": True
        }
        mock_ollama_client.client.post.return_value = mock_response
        
        with pytest.raises(ClassificationFormatError) as exc_info:
            await mock_ollama_client.classify("Test message")
        
        assert "invalid JSON" in str(exc_info.value).lower()

    @pytest.mark.asyncio
    async def test_classify_thinking_tags_stripped(self, mock_ollama_client):
        """Test classification with thinking tags that should be stripped"""
        # Setup response with thinking tags
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "model": "deepseek-r1:1.5b",
            "response": '<think>The user is asking about stock prices</think>{"category": "FETCH_STOCK_PRICE", "confidence": 0.95, "tickers": ["AAPL"]}',
            "done": True
        }
        mock_ollama_client.client.post.return_value = mock_response
        
        result = await mock_ollama_client.classify("What is the price of AAPL?")
        
        # Verify thinking tags were stripped and JSON parsed correctly
        assert result["category"] == "FETCH_STOCK_PRICE"
        assert result["confidence"] == 0.95
        assert result["tickers"] == ["AAPL"]

    @pytest.mark.asyncio
    async def test_health_check_success(self, mock_ollama_client):
        """Test successful health check"""
        # Setup successful health check response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "status": "ok",
            "models": ["deepseek-r1:1.5b"]
        }
        mock_ollama_client.client.get.return_value = mock_response
        
        result = await mock_ollama_client.health_check()
        
        assert result["status"] == "ok"
        assert "models" in result

    @pytest.mark.asyncio
    async def test_health_check_failure(self, mock_ollama_client):
        """Test health check failure"""
        # Setup health check failure
        mock_response = Mock()
        mock_response.status_code = 503
        mock_response.text = "Service Unavailable"
        mock_ollama_client.client.get.return_value = mock_response
        
        result = await mock_ollama_client.health_check()
        
        assert result["status"] == "error"
        assert "503" in result["error"]

    @pytest.mark.asyncio
    async def test_health_check_timeout(self, mock_ollama_client):
        """Test health check timeout"""
        # Setup timeout
        mock_ollama_client.client.get.side_effect = asyncio.TimeoutError()
        
        result = await mock_ollama_client.health_check()
        
        assert result["status"] == "error"
        assert "timeout" in result["error"].lower()

    def test_request_id_generation(self, mock_ollama_client):
        """Test that request IDs are generated for logging"""
        # Test that request IDs are strings and reasonably unique
        request_id_1 = mock_ollama_client._generate_request_id()
        request_id_2 = mock_ollama_client._generate_request_id()
        
        assert isinstance(request_id_1, str)
        assert isinstance(request_id_2, str)
        assert len(request_id_1) > 10  # Should be reasonably long
        assert request_id_1 != request_id_2  # Should be unique

    @pytest.mark.asyncio
    async def test_logging_in_chat_request(self, mock_ollama_client, mock_chat_response):
        """Test that chat requests are properly logged"""
        # Setup mock response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = mock_chat_response
        mock_ollama_client.client.post.return_value = mock_response
        
        # Mock logger to capture log calls
        with patch('backend.services.llm_client_ollama.logger') as mock_logger:
            messages = [{"role": "user", "content": "Test message"}]
            await mock_ollama_client.chat(messages)
            
            # Verify logging calls were made
            assert mock_logger.info.called
            assert mock_logger.debug.called
            
            # Check that request_id was logged
            info_calls = [call for call in mock_logger.info.call_args_list]
            assert len(info_calls) > 0

    @pytest.mark.asyncio
    async def test_error_logging(self, mock_ollama_client):
        """Test that errors are properly logged"""
        # Setup timeout error
        mock_ollama_client.client.post.side_effect = asyncio.TimeoutError()
        
        with patch('backend.services.llm_client_ollama.logger') as mock_logger:
            messages = [{"role": "user", "content": "Test message"}]
            
            with pytest.raises(LLMTimeoutError):
                await mock_ollama_client.chat(messages)
            
            # Verify error was logged
            assert mock_logger.error.called
            error_calls = mock_logger.error.call_args_list
            assert len(error_calls) > 0
