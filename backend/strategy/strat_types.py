# types.py - dataclasses/pydantic: Signal, EntryPlan, Recommendation, TradePlan
# TODO: Implement strategy data types and models
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Literal, Optional
from datetime import datetime

ActionT = Literal["BUY", "ADD", "SELL", "HOLD"]
ReasonT = Literal["MM", "MR", "NONE"]

@dataclass
class TradeLeg:
    """A single planned or executed leg."""
    timestamp: Optional[datetime]
    entry: float
    shares: int
    tp: float
    sl: float
    meta_proba: Optional[float] = None
    reason: Optional[ReasonT] = None

@dataclass
class TradePlan:
    """Recommendation response for one ticker."""
    ticker: str
    action: ActionT            # BUY, ADD, SELL, HOLD
    side: Literal["long"]      # shorts disabled by default
    shares: int
    entry: Optional[float]
    tp: Optional[float]
    sl: Optional[float]
    reason: ReasonT
    meta_proba: Optional[float]
    features: Dict[str, float] = field(default_factory=dict)
    legs: List[TradeLeg] = field(default_factory=list)
    notes: Optional[str] = None

