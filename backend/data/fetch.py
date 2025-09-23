# fetch.py - Data fetching utilities
import pandas as pd
import yfinance as yf
from typing import Dict, List, Optional
from datetime import datetime, timedelta, timezone
import sys
import os
import logging
from pathlib import Path

# Add data_fetchers to path
sys.path.append(os.path.join(os.path.dirname(__file__), '../../data_fetchers'))
from news_fetcher import NewsFetcher

logger = logging.getLogger(__name__)

class YFinanceAdapter:
    """Adapter for yfinance data fetching."""
    
    def __init__(self, interval="1d", start=None, end=None):
        self.interval = interval
        self.start = start
        self.end = end
    
    def load_raw_df(self, tickers: List[str]) -> pd.DataFrame:
        """
        Load raw price data for multiple tickers.
        
        Args:
            tickers: List of ticker symbols
            
        Returns:
            DataFrame with multi-index columns
        """
        try:
            if not tickers:
                return pd.DataFrame()
            
            # Download data
            data = yf.download(
                tickers, 
                start=self.start, 
                end=self.end,
                interval=self.interval,
                group_by='ticker',
                progress=False
            )
            
            if data.empty:
                return pd.DataFrame()
            
            # Ensure multi-index columns
            if len(tickers) == 1 and not isinstance(data.columns, pd.MultiIndex):
                # Single ticker case
                ticker = tickers[0]
                data.columns = pd.MultiIndex.from_tuples([(ticker, col) for col in data.columns])
            
            return data
            
        except Exception as e:
            print(f"Error loading data: {e}")
            return pd.DataFrame()
    
    def load_single_df(self, ticker: str) -> pd.DataFrame:
        """Load data for a single ticker."""
        data = self.load_raw_df([ticker])
        if data.empty:
            return pd.DataFrame()
        
        # Extract single ticker data
        if isinstance(data.columns, pd.MultiIndex):
            return data[ticker]
        else:
            return data


class NewsAdapter:
    """Adapter for NewsFetcher to provide normalized news data."""
    
    def __init__(self, db_path: Optional[str] = None, cache_url: Optional[str] = None):
        """
        Initialize news adapter.
        
        Args:
            db_path: Path to SQLite database (defaults to ../db/portai.db relative to this file)
            cache_url: Optional Redis cache URL
        """
        self.news_fetcher = NewsFetcher(db_path)
        self.cache_url = cache_url
        self.memory_cache = {}  # Simple in-memory cache for dev
        self.cache_ttl_seconds = 300  # 5 minutes TTL
        
        # Metrics counters
        self.request_count = 0
        self.cache_hit_count = 0
        self.error_count = 0
    
    def get_latest_news(self, query: Optional[str] = None, limit: int = 50, since: Optional[datetime] = None) -> List[Dict]:
        """
        Get latest financial news.
        
        Args:
            query: Search query for news
            limit: Maximum number of news items
            since: Only return news published after this time
            
        Returns:
            List of normalized news items
        """
        self.request_count += 1
        
        try:
            # Generate cache key
            cache_key = f"latest_news:{query}:{limit}:{since}"
            
            # Check cache first
            cached_result = self._get_from_cache(cache_key)
            if cached_result is not None:
                self.cache_hit_count += 1
                logger.info(f"Cache hit for latest news query: {query}")
                return self._filter_by_since(cached_result, since)
            
            # Fetch from NewsFetcher
            logger.info(f"Fetching latest news - query: {query}, limit: {limit}, since: {since}")
            news_items = self.news_fetcher.get_news(query=query, limit=limit)
            
            # Normalize news items
            normalized_items = self._normalize_news_items(news_items)
            
            # Cache the result
            self._set_cache(cache_key, normalized_items)
            
            logger.info(f"Fetched {len(normalized_items)} news items for query: {query}")
            return self._filter_by_since(normalized_items, since)
            
        except Exception as e:
            self.error_count += 1
            logger.error(f"Error fetching latest news: {e}")
            # Return cached data if available
            cached_result = self._get_from_cache(cache_key)
            if cached_result:
                return self._filter_by_since(cached_result, since)
            return []
    
    def get_company_news(self, ticker: str, limit: int = 50, since: Optional[datetime] = None) -> List[Dict]:
        """
        Get news for a specific company/ticker.
        
        Args:
            ticker: Stock ticker symbol
            limit: Maximum number of news items
            since: Only return news published after this time
            
        Returns:
            List of normalized news items
        """
        self.request_count += 1
        
        try:
            # Generate cache key
            cache_key = f"company_news:{ticker}:{limit}:{since}"
            
            # Check cache first
            cached_result = self._get_from_cache(cache_key)
            if cached_result is not None:
                self.cache_hit_count += 1
                logger.info(f"Cache hit for company news: {ticker}")
                return self._filter_by_since(cached_result, since)
            
            # Fetch from NewsFetcher with ticker as query
            logger.info(f"Fetching company news for {ticker} - limit: {limit}, since: {since}")
            news_items = self.news_fetcher.get_news(query=ticker, limit=limit)
            
            # Normalize news items and add ticker
            normalized_items = self._normalize_news_items(news_items, ticker=ticker)
            
            # Cache the result
            self._set_cache(cache_key, normalized_items)
            
            logger.info(f"Fetched {len(normalized_items)} news items for {ticker}")
            return self._filter_by_since(normalized_items, since)
            
        except Exception as e:
            self.error_count += 1
            logger.error(f"Error fetching company news for {ticker}: {e}")
            # Return cached data if available
            cached_result = self._get_from_cache(cache_key)
            if cached_result:
                return self._filter_by_since(cached_result, since)
            return []
    
    def _normalize_news_items(self, news_items: List[Dict], ticker: Optional[str] = None) -> List[Dict]:
        """Normalize news items to standard format."""
        normalized_items = []
        
        for item in news_items:
            try:
                # Parse published date
                published_at = item.get('published_at')
                if isinstance(published_at, str):
                    # Handle ISO format
                    if published_at.endswith('Z'):
                        published_at = published_at[:-1] + '+00:00'
                    published_at = datetime.fromisoformat(published_at)
                elif isinstance(published_at, datetime):
                    pass  # Already a datetime
                else:
                    published_at = datetime.now(timezone.utc)
                
                # Ensure UTC timezone
                if published_at.tzinfo is None:
                    published_at = published_at.replace(tzinfo=timezone.utc)
                else:
                    published_at = published_at.astimezone(timezone.utc)
                
                normalized_item = {
                    'published_at': published_at.isoformat(),
                    'source': item.get('source', 'Unknown'),
                    'title': item.get('title', ''),
                    'url': item.get('url', ''),
                    'summary': item.get('summary', ''),
                    'ticker': ticker or item.get('ticker', ''),
                    'category': item.get('category', 'market')
                }
                
                normalized_items.append(normalized_item)
                
            except Exception as e:
                logger.warning(f"Error normalizing news item: {e}")
                continue
        
        return normalized_items
    
    def _filter_by_since(self, news_items: List[Dict], since: Optional[datetime]) -> List[Dict]:
        """Filter news items by since date."""
        if since is None:
            return news_items
        
        # Ensure since is timezone-aware
        if since.tzinfo is None:
            since = since.replace(tzinfo=timezone.utc)
        else:
            since = since.astimezone(timezone.utc)
        
        filtered_items = []
        for item in news_items:
            try:
                item_published = datetime.fromisoformat(item['published_at'].replace('Z', '+00:00'))
                if item_published > since:
                    filtered_items.append(item)
            except Exception as e:
                logger.warning(f"Error parsing published_at for filtering: {e}")
                continue
        
        return filtered_items
    
    def _get_from_cache(self, key: str) -> Optional[List[Dict]]:
        """Get item from cache."""
        if self.cache_url:
            # TODO: Implement Redis cache
            return None
        
        # Use in-memory cache
        if key in self.memory_cache:
            item, timestamp = self.memory_cache[key]
            if datetime.now(timezone.utc).timestamp() - timestamp < self.cache_ttl_seconds:
                return item
            else:
                del self.memory_cache[key]
        
        return None
    
    def _set_cache(self, key: str, value: List[Dict]):
        """Set item in cache."""
        if self.cache_url:
            # TODO: Implement Redis cache
            return
        
        # Use in-memory cache
        self.memory_cache[key] = (value, datetime.now(timezone.utc).timestamp())
    
    def get_metrics(self) -> Dict:
        """Get adapter metrics."""
        return {
            'request_count': self.request_count,
            'cache_hit_count': self.cache_hit_count,
            'error_count': self.error_count,
            'cache_hit_rate': self.cache_hit_count / max(self.request_count, 1),
            'memory_cache_size': len(self.memory_cache)
        }