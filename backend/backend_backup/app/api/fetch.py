# fetch.py - Data fetching endpoints
from fastapi import APIRouter, HTTPException, Query, Depends
from typing import Optional, List
from datetime import datetime
from ...data.price_adapter import PriceFetcherAdapter
from ...data.fetch import NewsAdapter
from ...models.requests import PriceResponse
from ...models.schemas import NewsItemOut

# Create router
router = APIRouter(prefix="/api/fetch", tags=["Data Fetching"])

# Initialize data fetchers
data_fetcher = PriceFetcherAdapter()
news_adapter = NewsAdapter()

# Dependency injection
def get_news_adapter() -> NewsAdapter:
    """Get news adapter dependency."""
    return news_adapter

@router.get("/price/{ticker}", response_model=PriceResponse)
async def get_stock_price(ticker: str):
    """
    Get current stock price and market data.
    
    Args:
        ticker: Stock ticker symbol
        
    Returns:
        Current price data
    """
    try:
        # Get price data from fetcher
        df = data_fetcher.load_single_df(ticker)
        
        if df.empty:
            raise HTTPException(status_code=404, detail=f"No data found for ticker {ticker}")
        
        # Filter out rows with NaN values in price columns
        price_columns = ['open', 'high', 'low', 'close']
        df_clean = df.dropna(subset=price_columns)
        
        if df_clean.empty:
            raise HTTPException(status_code=404, detail=f"No valid price data found for ticker {ticker}")
        
        # Get latest valid price data
        latest = df_clean.iloc[-1]
        
        # Handle NaN values
        import numpy as np
        
        current_price = float(latest['close']) if not np.isnan(latest['close']) else None
        open_price = float(latest['open']) if not np.isnan(latest['open']) else None
        volume = int(latest['volume']) if not np.isnan(latest['volume']) else 0
        
        # If we don't have valid price data, return 404
        if current_price is None or current_price <= 0:
            raise HTTPException(status_code=404, detail=f"No valid price data found for ticker {ticker}")
        
        # Calculate change and change_percent
        if open_price is not None and open_price > 0:
            change = current_price - open_price
            change_percent = (change / open_price) * 100
        else:
            change = 0.0
            change_percent = 0.0
        
        return PriceResponse(
            ticker=ticker,
            current_price=current_price,
            change=change,
            change_percent=change_percent,
            volume=volume,
            market_cap=None,  # Would need additional data source
            timestamp=latest.name
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching price data: {str(e)}")

@router.get("/data/{ticker}")
async def get_stock_data(ticker: str, days: int = 90):
    """
    Get historical stock data with indicators.
    
    Args:
        ticker: Stock ticker symbol
        days: Number of days to fetch
        
    Returns:
        Historical data with indicators
    """
    try:
        # Get data from fetcher
        df = data_fetcher.load_single_df(ticker)
        
        if df.empty:
            raise HTTPException(status_code=404, detail=f"No data found for ticker {ticker}")
        
        # Return last N days
        recent_data = df.tail(days)
        
        return {
            "ticker": ticker,
            "data": recent_data.to_dict('records'),
            "columns": list(recent_data.columns),
            "count": len(recent_data)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching data: {str(e)}")

@router.get("/news", response_model=List[NewsItemOut])
async def get_financial_news(
    query: Optional[str] = Query(None, description="Search query for news"),
    limit: int = Query(10, ge=1, le=100, description="Maximum number of news items"),
    since: Optional[str] = Query(None, description="Only return news published after this time (ISO 8601)"),
    news_adapter: NewsAdapter = Depends(get_news_adapter)
):
    """
    Get financial news.
    
    Args:
        query: Search query for news
        limit: Maximum number of news items (1-100)
        since: Only return news published after this time (ISO 8601 UTC format)
        news_adapter: News adapter dependency
        
    Returns:
        List of financial news items
        
    Raises:
        400: Invalid parameters
        502: Provider failure
        429: Rate limited
    """
    try:
        # Parse since parameter
        since_dt = None
        if since:
            try:
                since_dt = datetime.fromisoformat(since.replace('Z', '+00:00'))
            except ValueError:
                raise HTTPException(
                    status_code=400,
                    detail="Invalid 'since' parameter format. Use ISO 8601 format (e.g., 2025-01-19T10:30:00Z)"
                )
        
        # Get news from adapter
        news_items = news_adapter.get_latest_news(
            query=query,
            limit=limit,
            since=since_dt
        )
        
        return news_items
        
    except HTTPException:
        raise
    except Exception as e:
        # Log the error for debugging
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Error fetching financial news: {e}")
        
        # Return appropriate error based on error type
        if "rate limit" in str(e).lower():
            raise HTTPException(status_code=429, detail="Rate limit exceeded")
        else:
            raise HTTPException(status_code=502, detail="News provider error")

@router.get("/news/{ticker}", response_model=List[NewsItemOut])
async def get_company_news(
    ticker: str,
    limit: int = Query(10, ge=1, le=100, description="Maximum number of news items"),
    since: Optional[str] = Query(None, description="Only return news published after this time (ISO 8601)"),
    news_adapter: NewsAdapter = Depends(get_news_adapter)
):
    """
    Get news for a specific company/ticker.
    
    Args:
        ticker: Stock ticker symbol
        limit: Maximum number of news items (1-100)
        since: Only return news published after this time (ISO 8601 UTC format)
        news_adapter: News adapter dependency
        
    Returns:
        List of company-specific news items
        
    Raises:
        400: Invalid parameters
        502: Provider failure
        429: Rate limited
    """
    try:
        # Parse since parameter
        since_dt = None
        if since:
            try:
                since_dt = datetime.fromisoformat(since.replace('Z', '+00:00'))
            except ValueError:
                raise HTTPException(
                    status_code=400,
                    detail="Invalid 'since' parameter format. Use ISO 8601 format (e.g., 2025-01-19T10:30:00Z)"
                )
        
        # Get company news from adapter
        news_items = news_adapter.get_company_news(
            ticker=ticker,
            limit=limit,
            since=since_dt
        )
        
        return news_items
        
    except HTTPException:
        raise
    except Exception as e:
        # Log the error for debugging
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Error fetching company news for {ticker}: {e}")
        
        # Return appropriate error based on error type
        if "rate limit" in str(e).lower():
            raise HTTPException(status_code=429, detail="Rate limit exceeded")
        else:
            raise HTTPException(status_code=502, detail="News provider error")
