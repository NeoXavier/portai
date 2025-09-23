# test_intent_service.py - Unit tests for IntentService
"""
Unit tests for IntentService with mocked OllamaClient.
Tests valid JSON responses, invalid JSON fallback, and category mapping.
"""

import pytest
from unittest.mock import Mock, patch, AsyncMock
import json

from backend.services.intent import IntentService, IntentCategory, IntentResult
from backend.core.llm_exceptions import LLMProviderError, LLMInvalidResponseError


class TestIntentService:
    """Test suite for IntentService"""
    
    @pytest.fixture
    def mock_intent_service(self):
        """Create IntentService with mocked OllamaClient"""
        with patch('backend.services.intent.OllamaClient') as mock_ollama:
            service = IntentService()
            service.ollama_client = Mock()
            yield service
    
    @pytest.fixture
    def valid_intent_response(self):
        """Mock valid intent classification response"""
        return {
            "category": "FETCH_STOCK_PRICE",
            "confidence": 0.95,
            "tickers": ["AAPL"],
            "user_id": None,
            "trade_action": None,
            "quantity": None,
            "price": None,
            "query": None
        }
    
    @pytest.fixture
    def trade_intent_response(self):
        """Mock trade intent classification response"""
        return {
            "category": "USER_TRADE",
            "confidence": 0.90,
            "tickers": ["TSLA"],
            "user_id": "test_user",
            "trade_action": "buy",
            "quantity": 10,
            "price": None,
            "query": None
        }

    @pytest.mark.asyncio
    async def test_classify_valid_json_response(self, mock_intent_service, valid_intent_response):
        """Test classification with valid JSON response from LLM"""
        # Setup mock OllamaClient response
        mock_intent_service.ollama_client.classify.return_value = valid_intent_response
        
        result = await mock_intent_service.classify("What is the price of AAPL?")
        
        # Verify result
        assert isinstance(result, IntentResult)
        assert result.category == IntentCategory.FETCH_STOCK_PRICE
        assert result.confidence == 0.95
        assert result.tickers == ["AAPL"]
        assert result.user_id is None
        
        # Verify OllamaClient was called
        mock_intent_service.ollama_client.classify.assert_called_once_with("What is the price of AAPL?")

    @pytest.mark.asyncio
    async def test_classify_trade_intent(self, mock_intent_service, trade_intent_response):
        """Test classification of trade intent"""
        # Setup mock OllamaClient response
        mock_intent_service.ollama_client.classify.return_value = trade_intent_response
        
        result = await mock_intent_service.classify("Buy 10 shares of TSLA")
        
        # Verify result
        assert isinstance(result, IntentResult)
        assert result.category == IntentCategory.USER_TRADE
        assert result.confidence == 0.90
        assert result.tickers == ["TSLA"]
        assert result.user_id == "test_user"
        assert result.trade_action == "buy"
        assert result.quantity == 10

    @pytest.mark.asyncio
    async def test_classify_invalid_json_fallback(self, mock_intent_service):
        """Test fallback to regex when LLM returns invalid JSON"""
        # Setup mock OllamaClient to raise invalid response error
        mock_intent_service.ollama_client.classify.side_effect = LLMInvalidResponseError("Invalid JSON")
        
        # Mock the fallback method
        with patch.object(mock_intent_service, '_fallback_classify') as mock_fallback:
            mock_fallback.return_value = IntentResult(
                category=IntentCategory.FETCH_STOCK_PRICE,
                confidence=0.7,
                tickers=["AAPL"]
            )
            
            result = await mock_intent_service.classify("What is the price of AAPL?")
            
            # Verify fallback was called
            mock_fallback.assert_called_once_with("What is the price of AAPL?")
            
            # Verify result
            assert result.category == IntentCategory.FETCH_STOCK_PRICE
            assert result.tickers == ["AAPL"]

    @pytest.mark.asyncio
    async def test_classify_llm_provider_error(self, mock_intent_service):
        """Test handling of LLM provider errors"""
        # Setup mock OllamaClient to raise provider error
        mock_intent_service.ollama_client.classify.side_effect = LLMProviderError("LLM service down")
        
        # Mock the fallback method
        with patch.object(mock_intent_service, '_fallback_classify') as mock_fallback:
            mock_fallback.return_value = IntentResult(
                category=IntentCategory.UNKNOWN,
                confidence=0.1
            )
            
            result = await mock_intent_service.classify("Test message")
            
            # Verify fallback was called
            mock_fallback.assert_called_once_with("Test message")
            
            # Verify result
            assert result.category == IntentCategory.UNKNOWN

    def test_fallback_classify_stock_price(self, mock_intent_service):
        """Test fallback classification for stock price requests"""
        test_cases = [
            "What is the price of AAPL?",
            "Show me AAPL stock price",
            "How much is TSLA trading at?",
            "Current price for MSFT",
            "AAPL price now"
        ]
        
        for message in test_cases:
            result = mock_intent_service._fallback_classify(message)
            assert result.category == IntentCategory.FETCH_STOCK_PRICE
            assert len(result.tickers) > 0
            assert result.confidence > 0

    def test_fallback_classify_news(self, mock_intent_service):
        """Test fallback classification for news requests"""
        test_cases = [
            "Show me the latest news",
            "What's happening in the market?",
            "Financial news today",
            "Market updates",
            "News about inflation"
        ]
        
        for message in test_cases:
            result = mock_intent_service._fallback_classify(message)
            assert result.category == IntentCategory.FETCH_NEWS
            assert result.confidence > 0

    def test_fallback_classify_portfolio(self, mock_intent_service):
        """Test fallback classification for portfolio requests"""
        test_cases = [
            "Show my portfolio",
            "What stocks do I own?",
            "My holdings",
            "Portfolio summary"
        ]
        
        for message in test_cases:
            result = mock_intent_service._fallback_classify(message)
            assert result.category == IntentCategory.USER_PORTFOLIO
            assert result.confidence > 0

    def test_fallback_classify_trade(self, mock_intent_service):
        """Test fallback classification for trade requests"""
        test_cases = [
            "Buy 10 shares of AAPL",
            "Sell my TSLA stock",
            "Close my MSFT position",
            "Purchase GOOGL shares"
        ]
        
        for message in test_cases:
            result = mock_intent_service._fallback_classify(message)
            assert result.category == IntentCategory.USER_TRADE
            assert len(result.tickers) > 0
            assert result.trade_action in ["buy", "sell", "close"]
            assert result.confidence > 0

    def test_fallback_classify_recommendation(self, mock_intent_service):
        """Test fallback classification for recommendation requests"""
        test_cases = [
            "Recommend a stock to buy",
            "What should I invest in?",
            "Stock recommendation for AAPL",
            "Give me investment advice"
        ]
        
        for message in test_cases:
            result = mock_intent_service._fallback_classify(message)
            assert result.category in [IntentCategory.STOCK_RECOMMENDATION, IntentCategory.PORTFOLIO_RECOMMENDATION]
            assert result.confidence > 0

    def test_fallback_classify_shortlist(self, mock_intent_service):
        """Test fallback classification for shortlist requests"""
        test_cases = [
            "Show me a shortlist",
            "Top stock picks",
            "Best stocks to buy",
            "Stock recommendations"
        ]
        
        for message in test_cases:
            result = mock_intent_service._fallback_classify(message)
            assert result.category == IntentCategory.SHORTLIST
            assert result.confidence > 0

    def test_ticker_extraction(self, mock_intent_service):
        """Test ticker extraction from various message formats"""
        test_cases = [
            ("What is the price of AAPL?", ["AAPL"]),
            ("Buy 10 shares of TSLA", ["TSLA"]),
            ("Show me MSFT and GOOGL prices", ["MSFT", "GOOGL"]),
            ("News about NVDA stock", ["NVDA"]),
            ("Recommend AMZN", ["AMZN"])
        ]
        
        for message, expected_tickers in test_cases:
            result = mock_intent_service._fallback_classify(message)
            assert set(result.tickers) == set(expected_tickers)

    def test_confidence_scoring(self, mock_intent_service):
        """Test that confidence scores are reasonable"""
        test_messages = [
            "What is the price of AAPL?",  # Should have high confidence
            "Hello how are you?",  # Should have low confidence (UNKNOWN)
            "Buy 10 shares of TSLA",  # Should have high confidence
            "Random text without clear intent"  # Should have low confidence
        ]
        
        for message in test_messages:
            result = mock_intent_service._fallback_classify(message)
            assert 0.0 <= result.confidence <= 1.0
            assert result.confidence > 0.0  # Should always have some confidence

    def test_category_mapping_accuracy(self, mock_intent_service):
        """Test that category mapping is accurate for clear cases"""
        clear_cases = [
            ("What is the price of AAPL?", IntentCategory.FETCH_STOCK_PRICE),
            ("Show me the latest news", IntentCategory.FETCH_NEWS),
            ("Buy 10 shares of TSLA", IntentCategory.USER_TRADE),
            ("Show my portfolio", IntentCategory.USER_PORTFOLIO),
            ("Recommend AAPL stock", IntentCategory.STOCK_RECOMMENDATION),
            ("Give me a shortlist", IntentCategory.SHORTLIST)
        ]
        
        for message, expected_category in clear_cases:
            result = mock_intent_service._fallback_classify(message)
            assert result.category == expected_category, f"Failed for message: '{message}'"

    @pytest.mark.asyncio
    async def test_classify_with_logging(self, mock_intent_service, valid_intent_response):
        """Test that classification requests are properly logged"""
        # Setup mock response
        mock_intent_service.ollama_client.classify.return_value = valid_intent_response
        
        # Mock logger
        with patch('backend.services.intent.logger') as mock_logger:
            result = await mock_intent_service.classify("Test message")
            
            # Verify logging calls were made
            assert mock_logger.info.called
            assert mock_logger.debug.called
            
            # Check that request_id was logged
            info_calls = mock_logger.info.call_args_list
            assert len(info_calls) > 0

    @pytest.mark.asyncio
    async def test_classify_error_logging(self, mock_intent_service):
        """Test that classification errors are properly logged"""
        # Setup error
        mock_intent_service.ollama_client.classify.side_effect = LLMProviderError("Service down")
        
        with patch.object(mock_intent_service, '_fallback_classify') as mock_fallback:
            mock_fallback.return_value = IntentResult(
                category=IntentCategory.UNKNOWN,
                confidence=0.1
            )
            
            with patch('backend.services.intent.logger') as mock_logger:
                await mock_intent_service.classify("Test message")
                
                # Verify error was logged
                assert mock_logger.warning.called
                warning_calls = mock_logger.warning.call_args_list
                assert len(warning_calls) > 0

    def test_unknown_category_fallback(self, mock_intent_service):
        """Test that unclear messages default to UNKNOWN category"""
        unclear_messages = [
            "Hello",
            "How are you?",
            "Random text",
            "What's the weather like?",
            "Tell me a joke"
        ]
        
        for message in unclear_messages:
            result = mock_intent_service._fallback_classify(message)
            # Should either be UNKNOWN or have low confidence
            if result.category != IntentCategory.UNKNOWN:
                assert result.confidence < 0.5
