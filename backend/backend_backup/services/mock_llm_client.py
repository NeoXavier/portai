"""
Mock LLM client for development and testing when Ollama is not available.
"""
import json
import time
import random
from typing import Dict, Any, Optional
from ..core.llm_exceptions import LLMConnectionError, LLMTimeoutError, ClassificationFormatError


class MockLLMClient:
    """
    Mock LLM client that returns predefined responses for testing and development.
    """
    
    def __init__(self, response_delay: float = 1.0):
        """
        Initialize mock LLM client.
        
        Args:
            response_delay: Delay in seconds before returning response
        """
        self.response_delay = response_delay
        self.model = "mock-llm"
        
        # Mock responses for different intents
        self.mock_responses = {
            "stock_recommendation": {
                "answer": "Based on current analysis, NVDA shows strong momentum with a composite score of 8.2. The stock is trading at $420 with positive technical indicators. I recommend considering NVDA for your portfolio.",
                "intent": {
                    "category": "STOCK_RECOMMENDATION",
                    "tickers": ["NVDA"],
                    "confidence": 0.95
                },
                "route_hint": "/recommend/stock/NVDA",
                "facts": "Stock recommendation for NVDA: Strong momentum and quality scores, undervalued relative to growth prospects",
                "request_id": "mock-request-001",
                "latency_ms": 1500
            },
            
            "portfolio_recommendation": {
                "answer": "Based on your current portfolio, I recommend buying NVDA (10 shares at $420) for growth exposure, selling some TSLA (25 shares at $190) to reduce volatility, and adding GOOGL (5 shares at $145) for diversification.",
                "intent": {
                    "category": "PORTFOLIO_RECOMMENDATION",
                    "user_id": "test_user",
                    "confidence": 0.92
                },
                "route_hint": "/recommend/portfolio",
                "facts": "Portfolio recommendation for user test_user: Buy NVDA for growth, sell TSLA for volatility reduction, add GOOGL for diversification",
                "request_id": "mock-request-002",
                "latency_ms": 2000
            },
            
            "shortlist": {
                "answer": "Here are my top stock picks based on composite scoring: 1) NVDA (8.2/10) - Strong momentum and quality, 2) GOOGL (7.9/10) - Excellent fundamentals with reasonable valuation.",
                "intent": {
                    "category": "SHORTLIST",
                    "confidence": 0.88
                },
                "route_hint": "/recommend/shortlist",
                "facts": "Shortlist recommendations: NVDA (8.2/10), GOOGL (7.9/10), MSFT (7.5/10), AAPL (7.3/10), AMZN (7.1/10)",
                "request_id": "mock-request-003",
                "latency_ms": 1800
            },
            
            "fetch_news": {
                "answer": "Here's the latest news about inflation: The Federal Reserve's latest comments suggest continued monitoring of inflation trends. Key developments include updated CPI data and market reactions to monetary policy signals.",
                "intent": {
                    "category": "FETCH_NEWS",
                    "query": "inflation",
                    "confidence": 0.90
                },
                "route_hint": "/fetch/news",
                "facts": "Latest news about 'inflation': Federal Reserve inflation monitoring; Updated CPI data; Market reactions to monetary policy",
                "request_id": "mock-request-004",
                "latency_ms": 1200
            },
            
            "fetch_news_ticker": {
                "answer": "Here's the latest news about TSLA: Tesla reported strong delivery numbers for Q4, with production ramping up at new facilities. The stock responded positively to the news, showing continued investor confidence in the company's growth trajectory.",
                "intent": {
                    "category": "FETCH_NEWS_TICKER",
                    "tickers": ["TSLA"],
                    "confidence": 0.93
                },
                "route_hint": "/fetch/news/TSLA",
                "facts": "Latest news about TSLA: Strong Q4 delivery numbers; Production ramp at new facilities; Positive stock response",
                "request_id": "mock-request-005",
                "latency_ms": 1400
            },
            
            "fetch_stock_price": {
                "answer": "AAPL is currently trading at $155.00, up $2.50 (1.64%) from the previous close. Volume is 50M shares. The stock opened at $152.50 and reached a high of $156.00 during the session.",
                "intent": {
                    "category": "FETCH_STOCK_PRICE",
                    "tickers": ["AAPL"],
                    "confidence": 0.96
                },
                "route_hint": "/fetch/price/AAPL",
                "facts": "Stock price for AAPL: Current price: $155.00, Change: +2.50 (1.64%), Volume: 50,000,000",
                "request_id": "mock-request-006",
                "latency_ms": 800
            },
            
            "user_portfolio": {
                "answer": "Your portfolio shows a total value of $47,500 with unrealized P&L of $0. You have 2 positions: AAPL (100 shares at $155.00) and TSLA (50 shares at $190.00). Your watchlist includes NVDA, GOOGL, and MSFT.",
                "intent": {
                    "category": "USER_PORTFOLIO",
                    "user_id": "test_user",
                    "confidence": 0.94
                },
                "route_hint": "/test_user/portfolio",
                "facts": "Portfolio for user test_user: Total equity: $100,000.00, Positions: 2, Top holdings: AAPL: 100 shares @ $155.00; TSLA: 50 shares @ $190.00",
                "request_id": "mock-request-007",
                "latency_ms": 1000
            },
            
            "default": {
                "answer": "I'm a mock financial assistant. I can help you with stock recommendations, portfolio analysis, news updates, and trading decisions. What would you like to know?",
                "intent": {
                    "category": "UNKNOWN",
                    "confidence": 0.5
                },
                "route_hint": None,
                "facts": "Mock LLM response - no real data available",
                "request_id": "mock-request-default",
                "latency_ms": 500
            }
        }
    
    def health_check(self) -> Dict[str, Any]:
        """Mock health check."""
        return {
            "status": "ok",
            "model": self.model,
            "type": "mock",
            "message": "Mock LLM client is healthy"
        }
    
    def chat(self, message: str, system_prompt: Optional[str] = None, request_id: Optional[str] = None) -> str:
        """
        Mock chat response based on message content.
        
        Args:
            message: User message
            system_prompt: System prompt (ignored in mock)
            request_id: Request ID (ignored in mock)
            
        Returns:
            Mock response based on message content
        """
        time.sleep(self.response_delay)
        
        message_lower = message.lower()
        
        # Determine response type based on message content
        if any(word in message_lower for word in ["recommend", "nvda", "stock"]):
            response_type = "stock_recommendation"
        elif any(word in message_lower for word in ["portfolio", "buy", "watchlist"]):
            response_type = "portfolio_recommendation"
        elif any(word in message_lower for word in ["shortlist", "picks"]):
            response_type = "shortlist"
        elif any(word in message_lower for word in ["news", "inflation"]) and not any(ticker in message_lower.upper() for ticker in ["AAPL", "TSLA", "NVDA", "GOOGL", "MSFT"]):
            response_type = "fetch_news"
        elif any(word in message_lower for word in ["news"]) and any(ticker in message_lower.upper() for ticker in ["AAPL", "TSLA", "NVDA", "GOOGL", "MSFT"]):
            response_type = "fetch_news_ticker"
        elif any(word in message_lower for word in ["price", "aapl", "tsla", "nvda"]):
            response_type = "fetch_stock_price"
        elif any(word in message_lower for word in ["portfolio", "holdings", "equity"]):
            response_type = "user_portfolio"
        else:
            response_type = "default"
        
        response_data = self.mock_responses[response_type]
        return response_data["answer"]
    
    def classify(self, message: str, request_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Mock classification response based on message content.
        
        Args:
            message: User message to classify
            request_id: Request ID (ignored in mock)
            
        Returns:
            Mock classification result
        """
        time.sleep(self.response_delay)
        
        message_lower = message.lower()
        
        # Determine intent based on message content
        if any(word in message_lower for word in ["recommend", "nvda", "stock"]):
            response_type = "stock_recommendation"
        elif any(word in message_lower for word in ["portfolio", "buy", "watchlist"]):
            response_type = "portfolio_recommendation"
        elif any(word in message_lower for word in ["shortlist", "picks"]):
            response_type = "shortlist"
        elif any(word in message_lower for word in ["news", "inflation"]) and not any(ticker in message_lower.upper() for ticker in ["AAPL", "TSLA", "NVDA", "GOOGL", "MSFT"]):
            response_type = "fetch_news"
        elif any(word in message_lower for word in ["news"]) and any(ticker in message_lower.upper() for ticker in ["AAPL", "TSLA", "NVDA", "GOOGL", "MSFT"]):
            response_type = "fetch_news_ticker"
        elif any(word in message_lower for word in ["price", "aapl", "tsla", "nvda"]):
            response_type = "fetch_stock_price"
        elif any(word in message_lower for word in ["portfolio", "holdings", "equity"]):
            response_type = "user_portfolio"
        else:
            response_type = "default"
        
        response_data = self.mock_responses[response_type]
        return response_data["intent"]
