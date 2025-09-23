# universe.py - Default ticker universes and validators
import pandas as pd
from typing import List

def get_universe(kind: str = "default") -> List[str]:
    """
    Get ticker universe based on kind.
    
    Args:
        kind: Type of universe ("default", "custom", "combined")
        
    Returns:
        List of ticker symbols
    """
    # Default universe with major stocks
    default_tickers = [
        "AAPL", "MSFT", "GOOGL", "AMZN", "TSLA", "META", "NVDA", "BRK-B",
        "UNH", "JNJ", "JPM", "V", "PG", "XOM", "HD", "CVX", "MA", "PFE",
        "ABBV", "BAC", "AVGO", "PEP", "TMO", "COST", "WMT", "MRK", "ABT",
        "ACN", "VZ", "NFLX", "ADBE", "DHR", "TXN", "NKE", "CRM", "LIN",
        "T", "AMD", "QCOM", "PM", "HON", "SPGI", "INTU", "AMGN", "IBM"
    ]
    
    if kind == "default":
        return default_tickers
    elif kind == "custom":
        # Could load from file or database
        return default_tickers[:20]  # Smaller custom universe
    elif kind == "combined":
        # Combine default and custom
        return list(set(default_tickers + default_tickers[:10]))
    else:
        return default_tickers