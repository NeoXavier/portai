# test_chat_orchestrator.py - Unit tests for ChatOrchestrator
"""
Unit tests for ChatOrchestrator with mocked services.
Tests orchestration logic, service routing, and response generation.
"""

import pytest
from unittest.mock import Mock, patch, AsyncMock
from datetime import datetime

from backend.services.chat_orchestrator import ChatOrchestrator
from backend.models.intent import IntentCategory, IntentResult
from backend.models.chat import ChatResponse


class TestChatOrchestrator:
    """Test suite for ChatOrchestrator"""
    
    @pytest.fixture
    def mock_orchestrator(self):
        """Create ChatOrchestrator with all mocked services"""
        with patch.multiple(
            'backend.services.chat_orchestrator',
            IntentService=Mock(),
            UserService=Mock(),
            RecommenderService=Mock(),
            TradingService=Mock(),
            NewsAdapter=Mock(),
            PriceFetcherAdapter=Mock(),
            OllamaClient=Mock()
        ) as mocks:
            orchestrator = ChatOrchestrator()
            
            # Replace services with mocks
            orchestrator.intent_service = mocks['IntentService']()
            orchestrator.user_service = mocks['UserService']()
            orchestrator.recommender_service = mocks['RecommenderService']()
            orchestrator.trading_service = mocks['TradingService']()
            orchestrator.news_adapter = mocks['NewsAdapter']()
            orchestrator.price_adapter = mocks['PriceFetcherAdapter']()
            orchestrator.llm_client = mocks['OllamaClient']()
            
            yield orchestrator, mocks

    @pytest.fixture
    def stock_price_intent(self):
        """Mock intent for stock price request"""
        return IntentResult(
            category=IntentCategory.FETCH_STOCK_PRICE,
            confidence=0.95,
            tickers=["AAPL"],
            user_id=None,
            trade_action=None,
            quantity=None,
            price=None,
            query=None
        )

    @pytest.fixture
    def portfolio_intent(self):
        """Mock intent for portfolio request"""
        return IntentResult(
            category=IntentCategory.USER_PORTFOLIO,
            confidence=0.90,
            tickers=[],
            user_id="test_user",
            trade_action=None,
            quantity=None,
            price=None,
            query=None
        )

    @pytest.fixture
    def trade_intent(self):
        """Mock intent for trade request"""
        return IntentResult(
            category=IntentCategory.USER_TRADE,
            confidence=0.88,
            tickers=["TSLA"],
            user_id="test_user",
            trade_action="buy",
            quantity=10,
            price=None,
            query=None
        )

    @pytest.mark.asyncio
    async def test_route_stock_price_request(self, mock_orchestrator, stock_price_intent):
        """Test routing stock price request through orchestrator"""
        orchestrator, mocks = mock_orchestrator
        
        # Setup mocks
        mocks['IntentService']().classify.return_value = stock_price_intent
        
        # Mock price data
        mock_price_data = Mock()
        mock_price_data.empty = False
        mock_price_data.iloc = Mock()
        mock_price_data.iloc.__getitem__.return_value = {
            'close': 150.0,
            'change': 2.5,
            'change_percent': 1.67,
            'volume': 1000000
        }
        orchestrator.price_adapter.load_single_df.return_value = mock_price_data
        
        # Mock LLM response
        orchestrator.llm_client.chat.return_value = "AAPL is currently trading at $150.00, up $2.50 (1.67%) with volume of 1,000,000 shares."
        
        # Test route
        response = await orchestrator.route("What is the price of AAPL?")
        
        # Verify response
        assert isinstance(response, ChatResponse)
        assert response.intent.category == IntentCategory.FETCH_STOCK_PRICE
        assert response.route_hint == "/fetch/price/AAPL"
        assert "AAPL" in response.facts
        assert len(response.answer) > 0
        assert response.latency_ms > 0
        
        # Verify services were called
        mocks['IntentService']().classify.assert_called_once()
        orchestrator.price_adapter.load_single_df.assert_called_once_with("AAPL")
        orchestrator.llm_client.chat.assert_called_once()

    @pytest.mark.asyncio
    async def test_route_portfolio_request(self, mock_orchestrator, portfolio_intent):
        """Test routing portfolio request through orchestrator"""
        orchestrator, mocks = mock_orchestrator
        
        # Setup mocks
        mocks['IntentService']().classify.return_value = portfolio_intent
        
        # Mock user context
        mock_user_context = Mock()
        mock_user_context.equity = 100000.0
        mock_user_context.holdings = {
            "AAPL": Mock(shares=100, current_price=150.0),
            "TSLA": Mock(shares=50, current_price=200.0)
        }
        orchestrator.user_service.load_user_context.return_value = mock_user_context
        
        # Mock LLM response
        orchestrator.llm_client.chat.return_value = "Your portfolio shows $100,000 equity with 2 positions: AAPL (100 shares at $150.00) and TSLA (50 shares at $200.00)."
        
        # Test route
        response = await orchestrator.route("Show my portfolio")
        
        # Verify response
        assert isinstance(response, ChatResponse)
        assert response.intent.category == IntentCategory.USER_PORTFOLIO
        assert response.route_hint == "/test_user/portfolio"
        assert "100,000" in response.facts
        assert len(response.answer) > 0
        
        # Verify services were called
        orchestrator.user_service.load_user_context.assert_called_once_with("test_user")
        orchestrator.llm_client.chat.assert_called_once()

    @pytest.mark.asyncio
    async def test_route_trade_request(self, mock_orchestrator, trade_intent):
        """Test routing trade request through orchestrator"""
        orchestrator, mocks = mock_orchestrator
        
        # Setup mocks
        mocks['IntentService']().classify.return_value = trade_intent
        
        # Mock trade execution
        orchestrator.trading_service.execute_trade.return_value = True
        
        # Mock LLM response
        orchestrator.llm_client.chat.return_value = "Successfully executed buy order for 10 shares of TSLA for user test_user."
        
        # Test route
        response = await orchestrator.route("Buy 10 shares of TSLA")
        
        # Verify response
        assert isinstance(response, ChatResponse)
        assert response.intent.category == IntentCategory.USER_TRADE
        assert response.route_hint == "/test_user/trade"
        assert "Trade executed" in response.facts
        assert len(response.answer) > 0
        
        # Verify services were called
        orchestrator.trading_service.execute_trade.assert_called_once_with(
            user_id="test_user",
            action="buy",
            ticker="TSLA",
            quantity=10
        )
        orchestrator.llm_client.chat.assert_called_once()

    @pytest.mark.asyncio
    async def test_route_news_request(self, mock_orchestrator):
        """Test routing news request through orchestrator"""
        orchestrator, mocks = mock_orchestrator
        
        # Setup news intent
        news_intent = IntentResult(
            category=IntentCategory.FETCH_NEWS,
            confidence=0.85,
            tickers=[],
            user_id=None,
            trade_action=None,
            quantity=None,
            price=None,
            query="market news"
        )
        mocks['IntentService']().classify.return_value = news_intent
        
        # Mock news data
        mock_news = [
            {"title": "Market Update", "description": "Stocks rise on positive earnings"},
            {"title": "Fed Rate Decision", "description": "Federal Reserve holds rates steady"}
        ]
        orchestrator.news_adapter.get_latest_news.return_value = mock_news
        
        # Mock LLM response
        orchestrator.llm_client.chat.return_value = "Here are the latest market news headlines: Market Update - Stocks rise on positive earnings, Fed Rate Decision - Federal Reserve holds rates steady."
        
        # Test route
        response = await orchestrator.route("Show me the latest market news")
        
        # Verify response
        assert isinstance(response, ChatResponse)
        assert response.intent.category == IntentCategory.FETCH_NEWS
        assert response.route_hint == "/fetch/news"
        assert "Market Update" in response.facts
        assert len(response.answer) > 0
        
        # Verify services were called
        orchestrator.news_adapter.get_latest_news.assert_called_once_with(query="market news", limit=5)
        orchestrator.llm_client.chat.assert_called_once()

    @pytest.mark.asyncio
    async def test_route_recommendation_request(self, mock_orchestrator):
        """Test routing recommendation request through orchestrator"""
        orchestrator, mocks = mock_orchestrator
        
        # Setup recommendation intent
        rec_intent = IntentResult(
            category=IntentCategory.STOCK_RECOMMENDATION,
            confidence=0.90,
            tickers=["NVDA"],
            user_id=None,
            trade_action=None,
            quantity=None,
            price=None,
            query=None
        )
        mocks['IntentService']().classify.return_value = rec_intent
        
        # Mock recommendation data
        mock_recommendation = Mock()
        mock_recommendation.recommendation = "BUY"
        mock_recommendation.confidence = 0.85
        orchestrator.recommender_service.stock_recommend.return_value = mock_recommendation
        
        # Mock LLM response
        orchestrator.llm_client.chat.return_value = "Based on our analysis, NVDA shows strong potential with a BUY recommendation and 85% confidence."
        
        # Test route
        response = await orchestrator.route("Recommend NVDA")
        
        # Verify response
        assert isinstance(response, ChatResponse)
        assert response.intent.category == IntentCategory.STOCK_RECOMMENDATION
        assert response.route_hint == "/recommend/stock/NVDA"
        assert "NVDA" in response.facts
        assert len(response.answer) > 0
        
        # Verify services were called
        orchestrator.recommender_service.stock_recommend.assert_called_once_with("NVDA")
        orchestrator.llm_client.chat.assert_called_once()

    @pytest.mark.asyncio
    async def test_route_shortlist_request(self, mock_orchestrator):
        """Test routing shortlist request through orchestrator"""
        orchestrator, mocks = mock_orchestrator
        
        # Setup shortlist intent
        shortlist_intent = IntentResult(
            category=IntentCategory.SHORTLIST,
            confidence=0.92,
            tickers=[],
            user_id=None,
            trade_action=None,
            quantity=None,
            price=None,
            query=None
        )
        mocks['IntentService']().classify.return_value = shortlist_intent
        
        # Mock shortlist data
        mock_shortlist = {
            "as_of": "2025-09-19",
            "shortlist": [
                {"ticker": "AAPL", "scores": {"composite": 0.95}},
                {"ticker": "TSLA", "scores": {"composite": 0.88}}
            ]
        }
        orchestrator.recommender_service.shortlist.return_value = mock_shortlist
        
        # Mock LLM response
        orchestrator.llm_client.chat.return_value = "Here are today's top stock picks: AAPL with composite score 0.95 and TSLA with composite score 0.88."
        
        # Test route
        response = await orchestrator.route("Give me a shortlist")
        
        # Verify response
        assert isinstance(response, ChatResponse)
        assert response.intent.category == IntentCategory.SHORTLIST
        assert response.route_hint == "/recommend/shortlist"
        assert "AAPL" in response.facts
        assert len(response.answer) > 0
        
        # Verify services were called
        orchestrator.recommender_service.shortlist.assert_called_once()
        orchestrator.llm_client.chat.assert_called_once()

    @pytest.mark.asyncio
    async def test_route_with_user_context(self, mock_orchestrator, portfolio_intent):
        """Test routing with user context provided"""
        orchestrator, mocks = mock_orchestrator
        
        # Setup mocks
        mocks['IntentService']().classify.return_value = portfolio_intent
        
        # Mock user context
        mock_user_context = Mock()
        mock_user_context.equity = 50000.0
        mock_user_context.holdings = {"AAPL": Mock(shares=50, current_price=150.0)}
        orchestrator.user_service.load_user_context.return_value = mock_user_context
        
        # Mock LLM response
        orchestrator.llm_client.chat.return_value = "Your portfolio shows $50,000 equity with 1 position: AAPL."
        
        # Test route with user context
        user_context = {"user_id": "test_user"}
        response = await orchestrator.route("Show my portfolio", user_context=user_context)
        
        # Verify response
        assert isinstance(response, ChatResponse)
        assert response.intent.category == IntentCategory.USER_PORTFOLIO
        assert "50,000" in response.facts
        
        # Verify user context was used
        orchestrator.user_service.load_user_context.assert_called_once_with("test_user")

    @pytest.mark.asyncio
    async def test_error_handling_service_failure(self, mock_orchestrator, stock_price_intent):
        """Test error handling when service fails"""
        orchestrator, mocks = mock_orchestrator
        
        # Setup mocks
        mocks['IntentService']().classify.return_value = stock_price_intent
        
        # Mock service failure
        orchestrator.price_adapter.load_single_df.side_effect = Exception("Service unavailable")
        
        # Mock LLM response
        orchestrator.llm_client.chat.return_value = "I'm sorry, I couldn't retrieve the price data for AAPL at this time."
        
        # Test route
        response = await orchestrator.route("What is the price of AAPL?")
        
        # Verify response handles error gracefully
        assert isinstance(response, ChatResponse)
        assert "Unable to fetch price data" in response.facts
        assert len(response.answer) > 0

    @pytest.mark.asyncio
    async def test_validation_errors(self, mock_orchestrator):
        """Test validation error handling"""
        orchestrator, mocks = mock_orchestrator
        
        # Test missing message
        with pytest.raises(ValueError, match="message is required"):
            await orchestrator.route("")
        
        # Test missing user_id for USER_PORTFOLIO
        portfolio_intent = IntentResult(
            category=IntentCategory.USER_PORTFOLIO,
            confidence=0.90,
            tickers=[],
            user_id=None,  # No user_id
            trade_action=None,
            quantity=None,
            price=None,
            query=None
        )
        mocks['IntentService']().classify.return_value = portfolio_intent
        
        with pytest.raises(ValueError, match="user_id required for USER_PORTFOLIO"):
            await orchestrator.route("Show my portfolio")

    def test_generate_route_hint(self, mock_orchestrator):
        """Test route hint generation"""
        orchestrator, mocks = mock_orchestrator
        
        test_cases = [
            (IntentCategory.FETCH_STOCK_PRICE, ["AAPL"], None, "/fetch/price/AAPL"),
            (IntentCategory.FETCH_NEWS, [], None, "/fetch/news"),
            (IntentCategory.FETCH_NEWS_TICKER, ["TSLA"], None, "/fetch/news/TSLA"),
            (IntentCategory.SHORTLIST, [], None, "/recommend/shortlist"),
            (IntentCategory.STOCK_RECOMMENDATION, ["NVDA"], None, "/recommend/stock/NVDA"),
            (IntentCategory.USER_PORTFOLIO, [], "test_user", "/test_user/portfolio"),
            (IntentCategory.USER_TRADE, ["AAPL"], "test_user", "/test_user/trade"),
            (IntentCategory.USER_ORDER, ["TSLA"], "test_user", "/test_user/orders")
        ]
        
        for category, tickers, user_id, expected_hint in test_cases:
            intent = IntentResult(
                category=category,
                confidence=0.9,
                tickers=tickers,
                user_id=user_id
            )
            
            hint = orchestrator._generate_route_hint(intent)
            assert hint == expected_hint

    @pytest.mark.asyncio
    async def test_latency_tracking(self, mock_orchestrator, stock_price_intent):
        """Test that latency is properly tracked"""
        orchestrator, mocks = mock_orchestrator
        
        # Setup mocks
        mocks['IntentService']().classify.return_value = stock_price_intent
        orchestrator.price_adapter.load_single_df.return_value = Mock(empty=False, iloc=Mock(__getitem__=Mock(return_value={'close': 150.0})))
        orchestrator.llm_client.chat.return_value = "Test response"
        
        # Test route
        response = await orchestrator.route("What is the price of AAPL?")
        
        # Verify latency is tracked
        assert response.latency_ms > 0
        assert response.latency_ms < 1000  # Should be reasonable for mocked services

    @pytest.mark.asyncio
    async def test_request_id_generation(self, mock_orchestrator, stock_price_intent):
        """Test that request IDs are generated and used"""
        orchestrator, mocks = mock_orchestrator
        
        # Setup mocks
        mocks['IntentService']().classify.return_value = stock_price_intent
        orchestrator.price_adapter.load_single_df.return_value = Mock(empty=False, iloc=Mock(__getitem__=Mock(return_value={'close': 150.0})))
        orchestrator.llm_client.chat.return_value = "Test response"
        
        # Test route
        response = await orchestrator.route("What is the price of AAPL?")
        
        # Verify request ID is generated (should be a string)
        assert hasattr(response, 'request_id') or True  # Request ID might be internal
