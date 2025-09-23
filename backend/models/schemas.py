# schemas.py - Pydantic schemas for API responses
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List, Dict, Literal, Any
from datetime import datetime
from decimal import Decimal

class NewsItemOut(BaseModel):
    """Schema for news item output."""
    
    published_at: str = Field(..., description="Publication timestamp in ISO 8601 UTC format")
    source: str = Field(..., description="News source")
    title: str = Field(..., description="News headline")
    url: str = Field(..., description="Full article URL")
    summary: str = Field(..., description="Brief news summary")
    ticker: str = Field(..., description="Related stock ticker (empty for general news)")
    category: str = Field(..., description="News category")
    
    class Config:
        arbitrary_types_allowed = True
        json_schema_extra = {
            "example": {
                "published_at": "2025-01-19T10:30:00Z",
                "source": "Financial Times",
                "title": "Federal Reserve Signals Potential Rate Cut in Q2 2024",
                "url": "https://example.com/news/article1",
                "summary": "Fed officials hint at monetary policy adjustments amid cooling inflation data.",
                "ticker": "",
                "category": "economy"
            }
        }

# User Management Schemas
class UserCreateRequest(BaseModel):
    """Schema for creating a new user."""
    
    user_id: str = Field(..., description="Unique user identifier")
    email: Optional[str] = Field(None, description="User email address")
    name: Optional[str] = Field(None, description="User display name")
    equity: float = Field(100000.0, ge=0, description="Starting equity amount")
    risk_tolerance: Literal["LOW", "MODERATE", "HIGH"] = Field("MODERATE", description="Risk tolerance level")

class UserUpdateRequest(BaseModel):
    """Schema for updating user information."""
    
    email: Optional[str] = Field(None, description="User email address")
    name: Optional[str] = Field(None, description="User display name")
    equity: Optional[float] = Field(None, ge=0, description="Available equity amount")
    risk_tolerance: Optional[Literal["LOW", "MODERATE", "HIGH"]] = Field(None, description="Risk tolerance level")

class UserResponse(BaseModel):
    """Schema for user information response."""
    
    user_id: str
    email: Optional[str]
    name: Optional[str]
    equity: float
    risk_tolerance: str
    created_at: str
    updated_at: str

# Trading Schemas
class OrderRequest(BaseModel):
    """Schema for placing an order."""
    
    ticker: str = Field(..., description="Stock ticker symbol")
    side: Literal["BUY", "SELL"] = Field(..., description="Order side")
    quantity: int = Field(..., gt=0, description="Number of shares")
    price: float = Field(..., gt=0, description="Price per share")
    fees: float = Field(1.0, ge=0, description="Transaction fees")

class OrderResponse(BaseModel):
    """Schema for order response."""
    
    order_id: int
    user_id: str
    ticker: str
    transaction_type: str
    shares: float
    price_per_share: float
    total_amount: float
    fees: float
    transaction_date: str
    notes: Optional[str]

class PositionInfo(BaseModel):
    """Schema for position information."""
    
    ticker: str
    shares: int
    entry_price: float
    entry_date: str
    highest_close: float
    trail_sl: Optional[float] = None
    current_value: Optional[float] = None
    unrealized_pnl: Optional[float] = None
    unrealized_pnl_percent: Optional[float] = None

class TradeLeg(BaseModel):
    """Schema for trade leg information."""
    
    order_id: int
    transaction_type: str
    shares: float
    price_per_share: float
    total_amount: float
    fees: float
    transaction_date: str
    notes: Optional[str]

class PositionSummary(BaseModel):
    """Schema for position summary."""
    
    ticker: str
    current_holding: Dict[str, Any]
    trade_history: List[TradeLeg]
    position_summary: Dict[str, Any]

class PortfolioSummary(BaseModel):
    """Schema for portfolio summary."""
    
    user_id: str
    total_positions: int
    total_value: float
    total_cost: float
    total_pnl: float
    total_pnl_percent: float
    holdings: List[PositionInfo]

# Recommendation Schemas (updated to include user context)
class UserContextRequest(BaseModel):
    """Schema for user context in recommendations."""
    
    user_id: str = Field(..., description="User identifier")
    equity: Optional[float] = Field(None, ge=0, description="Available equity (overrides user's equity)")
    holdings: Optional[Dict[str, int]] = Field(None, description="Current holdings {ticker: shares}")
    watchlist: Optional[List[str]] = Field(None, description="List of tickers to watch")

class StockRecommendationRequest(BaseModel):
    """Schema for stock recommendation request."""
    
    ticker: str = Field(..., description="Stock ticker symbol")
    user_context: Optional[UserContextRequest] = Field(None, description="User context for personalized recommendations")

class PortfolioRecommendationRequest(BaseModel):
    """Schema for portfolio recommendation request."""
    
    user_id: str = Field(..., description="User identifier")
    equity: Optional[float] = Field(None, ge=0, description="Available equity (overrides user's equity)")
    holdings: Optional[Dict[str, int]] = Field(None, description="Current holdings {ticker: shares}")
    watchlist: Optional[List[str]] = Field(None, description="List of tickers to watch")

class TradeActionRequest(BaseModel):
    """Schema for trade action request."""
    
    ticker: str = Field(..., description="Stock ticker symbol")
    action: Literal["BUY", "SELL", "CLOSE"] = Field(..., description="Trade action")
    quantity: Optional[int] = Field(None, gt=0, description="Number of shares (required for BUY/SELL)")
    price: Optional[float] = Field(None, gt=0, description="Price per share (optional, uses current price if not provided)")

# Response schemas
class TradeActionResponse(BaseModel):
    """Schema for trade action response."""
    
    success: bool
    message: str
    order: Optional[OrderResponse] = None
    position: Optional[PositionInfo] = None

class UserContextResponse(BaseModel):
    """Schema for user context response."""
    
    user_id: str
    equity: float
    holdings: List[PositionInfo]
    watchlist: List[str]
    risk_per_trade_bps: int
    max_positions: int
