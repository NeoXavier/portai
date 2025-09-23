"""
Stock Price Fetcher using yfinance
Fetches historical and real-time stock data with caching to database.
"""

import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, List, Tuple
import sqlite3
import logging
from pathlib import Path
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class PriceFetcher:
    """Fetches stock price data using yfinance and caches to database."""
    
    def __init__(self, db_path: str = "../db/portai.db"):
        """Initialize price fetcher with database connection."""
        self.db_path = db_path
        self.cache_ttl_hours = 1  # Cache TTL in hours
        
    def _get_db_connection(self) -> sqlite3.Connection:
        """Get database connection."""
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row  # Enable row factory for named access
            return conn
        except sqlite3.Error as e:
            logger.error(f"Database connection error: {e}")
            raise
    
    def _normalize_timestamp(self, timestamp) -> datetime:
        """Normalize timestamp to UTC."""
        if pd.isna(timestamp):
            return datetime.now(timezone.utc)
        
        if isinstance(timestamp, str):
            timestamp = pd.to_datetime(timestamp)
        
        # Handle timezone for pandas Timestamp or datetime objects
        if hasattr(timestamp, 'tz') and timestamp.tz is None:
            # pandas Timestamp without timezone - localize to UTC
            timestamp = timestamp.tz_localize(timezone.utc)
        elif hasattr(timestamp, 'tz') and timestamp.tz is not None:
            # pandas Timestamp with timezone - convert to UTC
            timestamp = timestamp.tz_convert(timezone.utc)
        elif hasattr(timestamp, 'tzinfo') and timestamp.tzinfo is None:
            # datetime object without timezone
            timestamp = timestamp.replace(tzinfo=timezone.utc)
        elif hasattr(timestamp, 'tzinfo') and timestamp.tzinfo is not None:
            # datetime object with timezone - already handled
            pass
        
        # Convert to Python datetime if it's a pandas Timestamp
        if hasattr(timestamp, 'to_pydatetime'):
            return timestamp.to_pydatetime()
        else:
            # Already a Python datetime
            return timestamp
    
    def _adjust_for_splits_dividends(self, data: pd.DataFrame, ticker: str) -> pd.DataFrame:
        """Adjust data for stock splits and dividends."""
        try:
            # Get stock info for splits and dividends
            stock = yf.Ticker(ticker)
            
            # Get splits
            splits = stock.splits
            if not splits.empty:
                for split_date, split_ratio in splits.items():
                    # Adjust prices before split date
                    mask = data.index < split_date
                    if mask.any():
                        data.loc[mask, ['Open', 'High', 'Low', 'Close']] *= split_ratio
                        data.loc[mask, 'Volume'] /= split_ratio
            
            # Get dividends
            dividends = stock.dividends
            if not dividends.empty:
                for div_date, div_amount in dividends.items():
                    # Adjust prices before dividend date
                    mask = data.index < div_date
                    if mask.any():
                        data.loc[mask, ['Open', 'High', 'Low', 'Close']] -= div_amount
            
            logger.info(f"Adjusted {ticker} data for {len(splits)} splits and {len(dividends)} dividends")
            
        except Exception as e:
            logger.warning(f"Could not adjust {ticker} for splits/dividends: {e}")
        
        return data
    
    def _fill_gaps(self, data: pd.DataFrame, start_date: datetime, end_date: datetime) -> pd.DataFrame:
        """Fill gaps in data with forward fill and handle holidays."""
        # Create complete date range (business days only)
        date_range = pd.bdate_range(start=start_date, end=end_date, freq='B')
        
        # Reindex with complete date range
        data = data.reindex(date_range)
        
        # Forward fill missing values (last known price)
        data = data.fillna(method='ffill')
        
        # Fill remaining gaps with previous close
        data = data.fillna(method='bfill')
        
        # For any remaining gaps, use the last available price
        if data.isna().any().any():
            last_valid_price = data.dropna().iloc[-1] if not data.dropna().empty else None
            if last_valid_price is not None:
                data = data.fillna(last_valid_price)
        
        return data
    
    def get_prices(self, ticker: str, start_date: datetime, end_date: datetime) -> pd.DataFrame:
        """
        Fetch historical stock prices for a given ticker and date range.
        
        Args:
            ticker: Stock symbol
            start_date: Start date for data
            end_date: End date for data
            
        Returns:
            DataFrame with OHLCV data, normalized and gap-filled
        """
        try:
            logger.info(f"Fetching prices for {ticker} from {start_date} to {end_date}")
            
            # Normalize dates to UTC
            start_date = self._normalize_timestamp(start_date)
            end_date = self._normalize_timestamp(end_date)
            
            # Fetch data from yfinance
            stock = yf.Ticker(ticker)
            data = stock.history(start=start_date, end=end_date, auto_adjust=False)
            
            if data.empty:
                logger.warning(f"No data returned for {ticker}")
                return pd.DataFrame()
            
            # Adjust for splits and dividends
            data = self._adjust_for_splits_dividends(data, ticker)
            
            # Fill gaps and handle holidays
            # data = self._fill_gaps(data, start_date, end_date)
            
            # Normalize timestamps to UTC
            data.index = data.index.map(self._normalize_timestamp)
            
            # Ensure all required columns exist
            required_columns = ['Open', 'High', 'Low', 'Close', 'Volume']
            for col in required_columns:
                if col not in data.columns:
                    data[col] = np.nan
            
            # Add adjusted close if not present
            if 'Adj Close' not in data.columns:
                data['Adj Close'] = data['Close']
            
            logger.info(f"Successfully fetched {len(data)} records for {ticker}")
            return data
            
        except Exception as e:
            logger.error(f"Error fetching prices for {ticker}: {e}")
            raise
    
    def get_recent_prices(self, ticker: str, days: int = 90) -> pd.DataFrame:
        """
        Fetch recent stock prices for a given ticker.
        
        Args:
            ticker: Stock symbol
            days: Number of days to fetch
            
        Returns:
            DataFrame with recent OHLCV data
        """
        # Use yesterday as end date to avoid including today (which has no market data yet)
        end_date = datetime.now(timezone.utc) - timedelta(days=1)
        start_date = end_date - timedelta(days=days)
        
        return self.get_prices(ticker, start_date, end_date)
    
    def get_current_price(self, ticker: str) -> Optional[Dict]:
        """
        Get current stock price and market data.
        
        Args:
            ticker: Stock symbol
            
        Returns:
            Dictionary with current price data or None if error
        """
        try:
            logger.info(f"Fetching current price for {ticker}")
            
            stock = yf.Ticker(ticker)
            info = stock.info
            
            # Get current price
            current_price = stock.history(period="1d")
            if current_price.empty:
                logger.warning(f"No current price data for {ticker}")
                return None
            
            # Extract price data
            latest = current_price.iloc[-1]
            
            # Calculate change from previous close
            if len(current_price) > 1:
                prev_close = current_price.iloc[-2]['Close']
                change_amount = latest['Close'] - prev_close
                change_percent = (change_amount / prev_close) * 100
            else:
                change_amount = 0
                change_percent = 0
            
            price_data = {
                'ticker': ticker,
                'current_price': float(latest['Close']),
                'change_amount': float(change_amount),
                'change_percent': float(change_percent),
                'volume': int(latest['Volume']),
                'market_cap': info.get('marketCap'),
                'high_52_week': info.get('fiftyTwoWeekHigh'),
                'low_52_week': info.get('fiftyTwoWeekLow'),
                'pe_ratio': info.get('trailingPE'),
                'dividend_yield': info.get('dividendYield'),
                'last_updated': datetime.now(timezone.utc)
            }
            
            # Cache to database
            self._cache_market_data(price_data)
            
            logger.info(f"Current price for {ticker}: ${price_data['current_price']:.2f}")
            return price_data
            
        except Exception as e:
            logger.error(f"Error fetching current price for {ticker}: {e}")
            return None
    
    def _cache_market_data(self, price_data: Dict):
        """Cache market data to database."""
        try:
            conn = self._get_db_connection()
            cursor = conn.cursor()
            
            # Insert or update market cache
            cursor.execute("""
                INSERT OR REPLACE INTO market_cache 
                (ticker, current_price, change_amount, change_percent, volume, 
                 market_cap, high_52_week, low_52_week, pe_ratio, dividend_yield, last_updated)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                price_data['ticker'],
                price_data['current_price'],
                price_data['change_amount'],
                price_data['change_percent'],
                price_data['volume'],
                price_data['market_cap'],
                price_data['high_52_week'],
                price_data['low_52_week'],
                price_data['pe_ratio'],
                price_data['dividend_yield'],
                price_data['last_updated']
            ))
            
            conn.commit()
            logger.info(f"Cached market data for {price_data['ticker']}")
            
        except sqlite3.Error as e:
            logger.error(f"Database error caching market data: {e}")
        finally:
            conn.close()
    
    def _cache_historical_data(self, ticker: str, data: pd.DataFrame):
        """Cache historical price data to database."""
        try:
            conn = self._get_db_connection()
            cursor = conn.cursor()
            
            # Insert historical prices
            for date, row in data.iterrows():
                cursor.execute("""
                    INSERT OR REPLACE INTO historical_prices 
                    (ticker, date, open_price, high_price, low_price, close_price, 
                     adjusted_close, volume, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    ticker,
                    date.date(),
                    float(row['Open']),
                    float(row['High']),
                    float(row['Low']),
                    float(row['Close']),
                    float(row['Adj Close']),
                    int(row['Volume']),
                    datetime.now(timezone.utc),
                    datetime.now(timezone.utc)
                ))
            
            conn.commit()
            logger.info(f"Cached {len(data)} historical records for {ticker}")
            
        except sqlite3.Error as e:
            logger.error(f"Database error caching historical data: {e}")
        finally:
            conn.close()
    
    def get_cached_price(self, ticker: str) -> Optional[Dict]:
        """Get cached price data from database."""
        try:
            conn = self._get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT * FROM market_cache 
                WHERE ticker = ? AND last_updated > datetime('now', '-{} hours')
            """.format(self.cache_ttl_hours), (ticker,))
            
            row = cursor.fetchone()
            if row:
                return dict(row)
            
            return None
            
        except sqlite3.Error as e:
            logger.error(f"Database error getting cached price: {e}")
            return None
        finally:
            conn.close()
    
    def refresh_cache(self, tickers: List[str] = None):
        """Refresh cache for specified tickers or all cached tickers."""
        if tickers is None:
            # Get all cached tickers
            try:
                conn = self._get_db_connection()
                cursor = conn.cursor()
                cursor.execute("SELECT ticker FROM market_cache")
                tickers = [row['ticker'] for row in cursor.fetchall()]
                conn.close()
            except sqlite3.Error as e:
                logger.error(f"Database error getting cached tickers: {e}")
                return
        
        logger.info(f"Refreshing cache for {len(tickers)} tickers")
        
        for ticker in tickers:
            try:
                self.get_current_price(ticker)
            except Exception as e:
                logger.error(f"Error refreshing cache for {ticker}: {e}")
        
        logger.info("Cache refresh completed")
