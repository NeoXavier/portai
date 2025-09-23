# responses.py - Pydantic response models (action, proba, TP/SL, rationale, etc.)
# TODO:
#
from pydantic import BaseModel
from typing import Literal

class StockRecommendation(BaseModel):
    ticker: str
    action: Literal["BUY","HOLD","SELL"]
    probability: float | None
    reason: Literal["MR","MM","NONE"]
    entry: float | None
    tp: float | None
    sl: float | None
    features: dict

class ShortlistResponse(BaseModel):
    items: list[StockRecommendation]

class PortfolioRecommendation(BaseModel):
    proposed_trades: list[StockRecommendation]  # include shares in features or extend model
