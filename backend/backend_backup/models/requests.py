from pydantic import BaseModel, Field, validator
from typing import Optional, List, Literal
from datetime import datetime, timezone
from enum import Enum

# Intent classification models
class IntentType(str, Enum):
    STOCK_PREDICTION = "stock_prediction"
    MARKET_NEWS = "market_news"
    GREETING = "greeting"
    UNKNOWN = "unknown"

class IntentRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=1000, description="User input text to classify")

    class Config:
        schema_extra = {
            "example": {
                "text": "What will AAPL stock price be in 2 days?"
            }
        }

class IntentResponse(BaseModel):
    intent: IntentType = Field(..., description="Classified intent of the user query")
    ticker: Optional[str] = Field(None, max_length=10, description="Stock ticker if identified")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence score for classification")

    class Config:
        schema_extra = {
            "example": {
                "intent": "stock_prediction",
                "ticker": "AAPL",
                "confidence": 0.95
            }
        }

# Stock prediction models
class PredictRequest(BaseModel):
    ticker: str = Field(..., min_length=1, max_length=10, description="Stock ticker symbol")
    horizon: int = Field(default=2, ge=1, le=30, description="Prediction horizon in days")

    class Config:
        schema_extra = {
            "example": {
                "ticker": "AAPL",
                "horizon": 2
            }
        }

class PredictResponse(BaseModel):
    ticker: str = Field(..., description="Stock ticker symbol")
    current_price: float = Field(..., gt=0, description="Current stock price")
    predicted_price: float = Field(..., gt=0, description="Predicted stock price")
    percentage_change: float = Field(..., description="Predicted percentage change")
    recommendation: Literal["BUY", "SELL", "HOLD"] = Field(..., description="Trading recommendation")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Prediction confidence")
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), description="Prediction timestamp")

    class Config:
        schema_extra = {
            "example": {
                "ticker": "AAPL",
                "current_price": 184.92,
                "predicted_price": 187.50,
                "percentage_change": 1.39,
                "recommendation": "BUY",
                "confidence": 0.78,
                "timestamp": "2025-01-19T00:00:00Z"
            }
        }

# Chat models
class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=1000, description="User chat message")
    user_id: Optional[str] = Field(None, max_length=100, description="Optional user identifier")

    class Config:
        schema_extra = {
            "example": {
                "message": "What's your prediction for Tesla stock?",
                "user_id": "user123"
            }
        }

class ChatResponse(BaseModel):
    response: str = Field(..., description="AI-generated response")
    intent: IntentType = Field(..., description="Classified intent of the user message")
    ticker: Optional[str] = Field(None, description="Stock ticker if relevant")
    prediction: Optional[PredictResponse] = Field(None, description="Stock prediction if requested")
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), description="Response timestamp")

    class Config:
        schema_extra = {
            "example": {
                "response": "Based on my analysis, Tesla (TSLA) shows a potential upward trend. My 2-day prediction suggests a 2.1% increase from $248.50 to $253.71. However, please note this is for informational purposes only and not financial advice.",
                "intent": "stock_prediction",
                "ticker": "TSLA",
                "prediction": {
                    "ticker": "TSLA",
                    "current_price": 248.50,
                    "predicted_price": 253.71,
                    "percentage_change": 2.1,
                    "recommendation": "BUY",
                    "confidence": 0.75,
                    "timestamp": "2025-01-19T00:00:00Z"
                },
                "timestamp": "2025-01-19T00:00:00Z"
            }
        }

# News models
class NewsItem(BaseModel):
    id: str = Field(..., description="Unique news item identifier")
    title: str = Field(..., max_length=200, description="News headline")
    summary: str = Field(..., max_length=500, description="Brief news summary")
    source: str = Field(..., max_length=100, description="News source")
    published_at: datetime = Field(..., description="Publication timestamp")
    category: Literal["market", "crypto", "earnings", "economy"] = Field(..., description="News category")
    url: str = Field(..., description="Full article URL")

    class Config:
        schema_extra = {
            "example": {
                "id": "news123",
                "title": "Federal Reserve Signals Potential Rate Cut in Q2 2024",
                "summary": "Fed officials hint at monetary policy adjustments amid cooling inflation data.",
                "source": "Financial Times",
                "published_at": "2025-01-19T00:00:00Z",
                "category": "economy",
                "url": "https://example.com/news/article123"
            }
        }

class NewsResponse(BaseModel):
    items: List[NewsItem] = Field(..., description="List of news items")
    total_count: int = Field(..., ge=0, description="Total number of news items")
    query: Optional[str] = Field(None, description="Search query if provided")

    class Config:
        schema_extra = {
            "example": {
                "items": [
                    {
                        "id": "news123",
                        "title": "Federal Reserve Signals Potential Rate Cut in Q2 2024",
                        "summary": "Fed officials hint at monetary policy adjustments amid cooling inflation data.",
                        "source": "Financial Times",
                        "published_at": "2025-01-19T00:00:00Z",
                        "category": "economy",
                        "url": "https://example.com/news/article123"
                    }
                ],
                "total_count": 1,
                "query": "federal reserve"
            }
        }

# Price models
class PriceResponse(BaseModel):
    ticker: str = Field(..., description="Stock ticker symbol")
    current_price: float = Field(..., gt=0, description="Current stock price")
    change: float = Field(..., description="Price change from previous close")
    change_percent: float = Field(..., description="Percentage change from previous close")
    volume: int = Field(..., ge=0, description="Trading volume")
    market_cap: Optional[float] = Field(None, gt=0, description="Market capitalization")
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), description="Price timestamp")

    class Config:
        schema_extra = {
            "example": {
                "ticker": "AAPL",
                "current_price": 184.92,
                "change": 2.85,
                "change_percent": 1.57,
                "volume": 45200000,
                "market_cap": 2900000000000,
                "timestamp": "2025-01-19T00:00:00Z"
            }
        }

# Error models
class ErrorResponse(BaseModel):
    error: str = Field(..., description="Error message")
    detail: Optional[str] = Field(None, description="Additional error details")
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), description="Error timestamp")

    class Config:
        schema_extra = {
            "example": {
                "error": "Invalid ticker symbol",
                "detail": "Ticker 'INVALID' not found in supported symbols",
                "timestamp": "2025-01-19T00:00:00Z"
            }
        }

class StockRecommendRequest(BaseModel):
    ticker: str

class ShortlistRequest(BaseModel):
    tickers: list[str]
    top_k: int = 10

class PortfolioRecommendRequest(BaseModel):
    equity: float
    holdings: dict[str, int]     # {"AAPL": 120, "MSFT": 0, ...}
    watchlist: list[str]
