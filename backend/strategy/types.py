# types.py - dataclasses/pydantic: Signal, EntryPlan, Recommendation, TradePlan
from dataclasses import dataclass
from typing import Optional, List, Dict, Any
from datetime import datetime

@dataclass
class TradeLeg:
    """Represents a single trade leg in a position."""
    timestamp: Optional[datetime]
    entry: float
    shares: int
    tp: float
    sl: float
    meta_proba: Optional[float]
    reason: str

@dataclass
class TradePlan:
    """Represents a trading recommendation/plan."""
    ticker: str
    action: str  # "BUY", "SELL", "HOLD", "ADD"
    side: str    # "long", "short"
    shares: int
    entry: Optional[float]
    tp: Optional[float]
    sl: Optional[float]
    reason: str
    meta_proba: Optional[float]
    features: Dict[str, float]
    legs: Optional[List[TradeLeg]] = None
    notes: Optional[str] = None

@dataclass
class PositionInfo:
    """Information about a user's position in a stock."""
    ticker: str
    shares: int
    entry_price: float
    current_price: float
    entry_date: Optional[datetime] = None
    highest_close: Optional[float] = None
    trail_sl: Optional[float] = None
    legs: Optional[List[TradeLeg]] = None

@dataclass
class UserContext:
    """User context for recommendations."""
    equity: float
    holdings: Dict[str, PositionInfo]
    watchlist: List[str]
    risk_per_trade_bps: Optional[int] = None
    max_positions: Optional[int] = None
