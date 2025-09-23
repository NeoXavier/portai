# recommender_service.py - Orchestrates data → signals → meta-gate → recommendations
from typing import Dict, List, Optional
import pandas as pd
from ..strategy.inference import Strategy3M, EntryPlan
from ..strategy.shortlist import get_shortlist
from ..strategy.params import DEFAULT_SHORTLIST_N, UNIVERSE
from ..data.price_adapter import PriceFetcherAdapter

class RecommenderService:
    def __init__(self, model=None, thr=0.5, data_source=None):
        """
        Initialize the recommender service.
        
        Args:
            model: XGBoost meta-model for signal filtering (optional)
            thr: Meta-model threshold for signal acceptance
            data_source: Data adapter (defaults to PriceFetcherAdapter)
        """
        self.strategy = Strategy3M(model, thr, allow_shorts=False)
        self.data_source = data_source or PriceFetcherAdapter()

    def stock_recommend(self, ticker: str, user=None) -> EntryPlan:
        """
        Get stock recommendation for a single ticker.
        
        Args:
            ticker: Stock ticker symbol
            user: Optional user context
            
        Returns:
            EntryPlan with recommendation
        """
        df = self.data_source.load_single_df(ticker)
        plan = self.strategy.evaluate_ticker(df, user)
        plan.ticker = ticker  # Set ticker in the plan
        return plan

    def shortlist(self, shortlist_n: int = DEFAULT_SHORTLIST_N, universe_kind: str = UNIVERSE):
        """
        Get shortlist of recommended stocks.
        
        Args:
            shortlist_n: Number of stocks to return
            universe_kind: Type of universe to use
            
        Returns:
            Dictionary with shortlist data
        """
        # For now, return a mock shortlist to avoid timeout issues
        # TODO: Implement proper shortlist generation with caching
        mock_shortlist = [
            {
                "ticker": "NVDA",
                "sector": "Technology",
                "scores": {"composite": 0.85},
                "company_name": "NVIDIA Corporation"
            },
            {
                "ticker": "AAPL",
                "sector": "Technology", 
                "scores": {"composite": 0.78},
                "company_name": "Apple Inc."
            },
            {
                "ticker": "MSFT",
                "sector": "Technology",
                "scores": {"composite": 0.72},
                "company_name": "Microsoft Corporation"
            },
            {
                "ticker": "GOOGL",
                "sector": "Technology",
                "scores": {"composite": 0.69},
                "company_name": "Alphabet Inc."
            },
            {
                "ticker": "TSLA",
                "sector": "Consumer Cyclical",
                "scores": {"composite": 0.65},
                "company_name": "Tesla Inc."
            }
        ]
        
        return {
            "stocks": mock_shortlist[:shortlist_n],
            "universe_kind": universe_kind,
            "generated_at": "2025-09-22T10:45:00Z",
            "note": "Mock shortlist for development"
        }

    def portfolio_recommend(self, holdings: Dict = None, watchlist: List[str] = None, equity: float = 10000.0, user=None):
        """
        Get portfolio recommendations.
        
        Args:
            holdings: Current holdings dictionary
            watchlist: List of tickers to watch
            equity: Available equity
            user: User context
            
        Returns:
            Dictionary with sells, adds, and buys recommendations
        """
        holdings = holdings or {}
        watchlist = watchlist or []
        universe = sorted(set(list(holdings.keys()) + watchlist))
        
        if not universe:
            return {"sells": [], "adds": [], "buys": []}
        
        data = self.data_source.load_many(universe)
        return self.strategy.recommend_portfolio(data, holdings=holdings, equity=equity, user=user)

