# price_adapter.py - Adapter for PriceFetcher to work with strategy modules
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import sys
import os
from pathlib import Path

# Add data_fetchers to path
sys.path.append(os.path.join(os.path.dirname(__file__), '../../data_fetchers'))
from price_fetcher import PriceFetcher

class PriceFetcherAdapter:
    """Adapter that wraps PriceFetcher to provide the interface expected by strategy modules."""
    
    def __init__(self, db_path: Optional[str] = None):
        """Initialize adapter with PriceFetcher."""
        if db_path is None:
            # Default to ../db/portai.db relative to this file
            current_dir = Path(__file__).parent
            db_path = str(current_dir.parent.parent / "db" / "portai.db")
        print(f"Initializing PriceFetcherAdapter with db_path: {db_path}")
        self.price_fetcher = PriceFetcher(db_path)
        
    def load_single_df(self, ticker: str) -> pd.DataFrame:
        """
        Load single ticker data with indicators and signals.
        
        Args:
            ticker: Stock ticker symbol
            
        Returns:
            DataFrame with OHLCV data, indicators, and signals
        """
        try:
            # Get recent price data (90 days should be enough for indicators)
            df = self.price_fetcher.get_recent_prices(ticker, days=90)
            
            if df.empty:
                return pd.DataFrame()
            
            # Add technical indicators
            df = self._add_indicators(df)
            
            # Add trading signals
            df = self._add_signals(df)
            
            return df
            
        except Exception as e:
            print(f"Error loading data for {ticker}: {e}")
            return pd.DataFrame()
    
    def load_many(self, tickers: List[str]) -> Dict[str, pd.DataFrame]:
        """
        Load data for multiple tickers.
        
        Args:
            tickers: List of ticker symbols
            
        Returns:
            Dictionary mapping ticker to DataFrame
        """
        result = {}
        for ticker in tickers:
            df = self.load_single_df(ticker)
            if not df.empty:
                result[ticker] = df
        return result
    
    def load_ticker_df(self, tickers: List[str]) -> Dict[str, pd.DataFrame]:
        """Alias for load_many for compatibility."""
        return self.load_many(tickers)
    
    def _add_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add technical indicators to the DataFrame."""
        if df.empty:
            return df
            
        # Ensure we have the required columns
        if 'Close' not in df.columns:
            return df
            
        close = df['Close']
        high = df.get('High', close)
        low = df.get('Low', close)
        volume = df.get('Volume', pd.Series(1, index=df.index))
        
        # RSI
        df['rsi'] = self._calculate_rsi(close, 14)
        
        # SMA
        df['sma50'] = close.rolling(50).mean()
        df['sma200'] = close.rolling(200).mean()
        
        # Bollinger Bands
        bb_mid, bb_up, bb_low = self._calculate_bollinger_bands(close, 20, 2.0)
        df['bb_mid'] = bb_mid
        df['bb_up'] = bb_up
        df['bb_low'] = bb_low
        
        # ATR
        df['atr'] = self._calculate_atr(high, low, close, 14)
        
        # Returns
        df['ret1'] = close.pct_change(1)
        df['ret5'] = close.pct_change(5)
        
        # Normalize column names to lowercase
        df.columns = [col.lower() for col in df.columns]
        
        return df
    
    def _add_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add trading signals to the DataFrame."""
        if df.empty:
            return df
            
        # Mean Reversion signals
        df['long_mr'] = (df['rsi'] < 30) & (df['close'] <= df['bb_low'])
        
        # Momentum signals
        df['long_mom'] = (
            (df['rsi'] >= 55) & (df['rsi'] <= 75) &
            (df['close'] > df['sma50']) &
            (df['close'] > df['sma200'])
        )
        
        # Short signals (disabled by default)
        df['short_mr'] = False
        df['short_mom'] = False
        
        return df
    
    def _calculate_rsi(self, close: pd.Series, window: int = 14) -> pd.Series:
        """Calculate RSI indicator."""
        delta = close.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=window).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=window).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        return rsi
    
    def _calculate_bollinger_bands(self, close: pd.Series, window: int = 20, num_std: float = 2.0) -> tuple:
        """Calculate Bollinger Bands."""
        rolling_mean = close.rolling(window).mean()
        rolling_std = close.rolling(window).std()
        
        upper_band = rolling_mean + (rolling_std * num_std)
        lower_band = rolling_mean - (rolling_std * num_std)
        
        return rolling_mean, upper_band, lower_band
    
    def _calculate_atr(self, high: pd.Series, low: pd.Series, close: pd.Series, window: int = 14) -> pd.Series:
        """Calculate Average True Range."""
        prev_close = close.shift(1)
        tr = pd.concat([
            high - low,
            (high - prev_close).abs(),
            (low - prev_close).abs()
        ], axis=1).max(axis=1)
        atr = tr.rolling(window).mean()
        return atr
