# intent.py - Intent classification models
"""
Pydantic models for intent classification results.
"""

from pydantic import BaseModel, Field, validator
from typing import List, Optional, Literal
from enum import Enum

class IntentCategory(str, Enum):
    """Intent categories for user queries."""
    STOCK_RECOMMENDATION = "STOCK_RECOMMENDATION"
    PORTFOLIO_RECOMMENDATION = "PORTFOLIO_RECOMMENDATION"
    SHORTLIST = "SHORTLIST"
    FETCH_NEWS = "FETCH_NEWS"
    FETCH_NEWS_TICKER = "FETCH_NEWS_TICKER"
    FETCH_STOCK_PRICE = "FETCH_STOCK_PRICE"
    USER_PORTFOLIO = "USER_PORTFOLIO"
    USER_TRADE = "USER_TRADE"
    USER_ORDER = "USER_ORDER"
    UNKNOWN = "UNKNOWN"

class TradeAction(str, Enum):
    """Trade actions for USER_TRADE category."""
    BUY = "BUY"
    SELL = "SELL"
    CLOSE = "CLOSE"

class IntentResult(BaseModel):
    """
    Result of intent classification containing category and extracted fields.
    """
    category: IntentCategory
    tickers: List[str] = Field(default_factory=list, max_items=5)
    user_id: Optional[str] = None
    query: Optional[str] = None
    trade_action: Optional[TradeAction] = None
    quantity: Optional[int] = Field(None, ge=1)
    price: Optional[float] = Field(None, ge=0.0)
    
    @validator('tickers', pre=True, each_item=True)
    def validate_tickers(cls, v):
        """Ensure tickers are uppercase and valid format."""
        if isinstance(v, str):
            # Remove any non-alphanumeric characters except dots and dashes
            import re
            cleaned = re.sub(r'[^A-Za-z0-9.-]', '', v.upper())
            # Validate ticker format: 1-5 chars, optionally followed by .XX or -XX
            if re.match(r'^[A-Z]{1,5}(?:[.-][A-Z]{1,2})?$', cleaned):
                return cleaned
            else:
                # If invalid format, try to extract valid part
                match = re.search(r'([A-Z]{1,5}(?:[.-][A-Z]{1,2})?)', cleaned)
                if match:
                    return match.group(1)
                return None
        return v
    
    @validator('tickers')
    def limit_tickers(cls, v):
        """Limit to maximum 5 tickers."""
        if len(v) > 5:
            return v[:5]
        return v
    
    @validator('quantity')
    def validate_quantity(cls, v):
        """Ensure quantity is positive integer."""
        if v is not None and v < 1:
            return None
        return v
    
    @validator('price')
    def validate_price(cls, v):
        """Ensure price is non-negative."""
        if v is not None and v < 0:
            return None
        return v
    
    class Config:
        use_enum_values = True
        validate_assignment = True
