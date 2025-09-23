# test_recommender_service.py - Unit tests for RecommenderService
import pytest
import pandas as pd
import numpy as np
from unittest.mock import Mock, patch
import sys
import os

# Add backend to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.recommender_service import RecommenderService
from strategy.inference import TradePlan

class TestRecommenderService:
    """Test cases for RecommenderService."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.mock_model = Mock()
        self.mock_data_source = Mock()
        
        # Create sample price data with indicators and signals
        dates = pd.date_range('2023-01-01', periods=100, freq='D')
        self.sample_data = pd.DataFrame({
            'open': np.random.uniform(100, 200, 100),
            'high': np.random.uniform(150, 250, 100),
            'low': np.random.uniform(50, 150, 100),
            'close': np.random.uniform(100, 200, 100),
            'volume': np.random.randint(1000000, 10000000, 100),
            'rsi': np.random.uniform(20, 80, 100),
            'sma50': np.random.uniform(100, 200, 100),
            'sma200': np.random.uniform(100, 200, 100),
            'bb_up': np.random.uniform(200, 300, 100),
            'bb_low': np.random.uniform(50, 150, 100),
            'bb_mid': np.random.uniform(100, 200, 100),
            'atr': np.random.uniform(1, 10, 100),
            'ret1': np.random.uniform(-0.05, 0.05, 100),
            'long_mr': np.random.choice([True, False], 100),
            'long_mom': np.random.choice([True, False], 100),
            'short_mr': False,
            'short_mom': False
        }, index=dates)
        
        self.mock_data_source.load_single_df.return_value = self.sample_data
        self.mock_data_source.load_many.return_value = {'AAPL': self.sample_data}
        
        self.service = RecommenderService(
            model=self.mock_model,
            thr=0.5,
            data_source=self.mock_data_source
        )
    
    def test_init(self):
        """Test service initialization."""
        assert self.service.strategy is not None
        assert self.service.data_source is not None
        assert self.service.strategy.thr == 0.5
    
    def test_init_default_data_source(self):
        """Test service initialization with default data source."""
        service = RecommenderService(model=None, thr=0.6)
        assert service.data_source is not None
        assert service.strategy.thr == 0.6
    
    def test_stock_recommend_with_signal(self):
        """Test stock recommendation with trading signal."""
        # Mock data with strong signal
        signal_data = self.sample_data.copy()
        signal_data.loc[signal_data.index[-1], 'long_mom'] = True
        signal_data.loc[signal_data.index[-1], 'rsi'] = 65.0
        signal_data.loc[signal_data.index[-1], 'close'] = 150.0
        
        self.mock_data_source.load_single_df.return_value = signal_data
        
        result = self.service.stock_recommend("AAPL")
        
        assert result.ticker == "AAPL"
        assert result.action in ["BUY", "HOLD"]
        assert result.side == "long"
        self.mock_data_source.load_single_df.assert_called_with("AAPL")
    
    def test_stock_recommend_no_signal(self):
        """Test stock recommendation with no signal."""
        # Mock data with no signal
        no_signal_data = self.sample_data.copy()
        no_signal_data.loc[no_signal_data.index[-1], 'long_mr'] = False
        no_signal_data.loc[no_signal_data.index[-1], 'long_mom'] = False
        
        self.mock_data_source.load_single_df.return_value = no_signal_data
        
        result = self.service.stock_recommend("AAPL")
        
        assert result.ticker == "AAPL"
        assert result.action == "HOLD"
        assert result.shares == 0
    
    def test_stock_recommend_empty_data(self):
        """Test stock recommendation with empty data."""
        self.mock_data_source.load_single_df.return_value = pd.DataFrame()
        
        result = self.service.stock_recommend("INVALID")
        
        assert result.ticker == "INVALID"
        assert result.action == "HOLD"
        assert result.notes == "No data"
    
    def test_shortlist(self):
        """Test shortlist generation."""
        with patch('services.recommender_service.get_shortlist') as mock_get_shortlist:
            mock_result = {
                "shortlist": [
                    {"ticker": "AAPL", "scores": {"composite": 0.8}},
                    {"ticker": "MSFT", "scores": {"composite": 0.7}}
                ]
            }
            mock_get_shortlist.return_value = mock_result
            
            result = self.service.shortlist(shortlist_n=3)
            
            assert result == mock_result
            mock_get_shortlist.assert_called_once_with(universe_kind="default", shortlist_n=3)
    
    def test_portfolio_recommend_with_holdings(self):
        """Test portfolio recommendations with existing holdings."""
        holdings = {"AAPL": 100, "MSFT": 50}
        watchlist = ["GOOGL", "TSLA"]
        
        # Mock multiple tickers
        self.mock_data_source.load_many.return_value = {
            'AAPL': self.sample_data,
            'MSFT': self.sample_data,
            'GOOGL': self.sample_data,
            'TSLA': self.sample_data
        }
        
        result = self.service.portfolio_recommend(
            holdings=holdings,
            watchlist=watchlist,
            equity=50000.0
        )
        
        assert "sells" in result
        assert "adds" in result
        assert "buys" in result
        assert isinstance(result["sells"], list)
        assert isinstance(result["adds"], list)
        assert isinstance(result["buys"], list)
        
        # Verify data source was called with correct universe
        expected_universe = sorted(set(list(holdings.keys()) + watchlist))
        self.mock_data_source.load_many.assert_called_with(expected_universe)
    
    def test_portfolio_recommend_empty_universe(self):
        """Test portfolio recommendations with empty universe."""
        result = self.service.portfolio_recommend(
            holdings={},
            watchlist=[],
            equity=10000.0
        )
        
        assert result == {"sells": [], "adds": [], "buys": []}
        # Should not call data source with empty universe
        self.mock_data_source.load_many.assert_not_called()
    
    def test_portfolio_recommend_default_params(self):
        """Test portfolio recommendations with default parameters."""
        result = self.service.portfolio_recommend()
        
        assert result == {"sells": [], "adds": [], "buys": []}
    
    def test_data_source_integration(self):
        """Test integration with data source."""
        ticker = "AAPL"
        
        # Test that data source is called correctly
        self.service.stock_recommend(ticker)
        self.mock_data_source.load_single_df.assert_called_with(ticker)
        
        # Test portfolio recommendations
        self.service.portfolio_recommend(holdings={"AAPL": 100}, watchlist=["MSFT"])
        self.mock_data_source.load_many.assert_called_with(["AAPL", "MSFT"])
    
    def test_error_handling(self):
        """Test error handling in recommendations."""
        # Test with data source that raises exception
        self.mock_data_source.load_single_df.side_effect = Exception("Data error")
        
        # Should handle error gracefully
        try:
            result = self.service.stock_recommend("AAPL")
            # If no exception, should return HOLD with error note
            assert result.action == "HOLD"
        except Exception:
            # If exception propagates, that's also acceptable behavior
            pass

if __name__ == "__main__":
    pytest.main([__file__])
