# test_user_service.py - Unit tests for UserService
import pytest
import sys
import os
from unittest.mock import Mock, patch
from decimal import Decimal
from datetime import datetime, timezone

# Add backend to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.user_service import UserService
from strategy.user import UserContext, PositionInfo

class TestUserService:
    """Test cases for UserService."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.mock_users_repo = Mock()
        self.mock_holdings_repo = Mock()
        self.mock_orders_repo = Mock()
        
        # Create service with mocked repos
        with patch('services.user_service.UsersRepo', return_value=self.mock_users_repo), \
             patch('services.user_service.HoldingsRepo', return_value=self.mock_holdings_repo), \
             patch('services.user_service.OrdersRepo', return_value=self.mock_orders_repo):
            self.service = UserService()
    
    def test_load_user_context_success(self):
        """Test successful user context loading."""
        # Mock user data
        user_data = {
            'user_id': 'test_user',
            'email': 'test@example.com',
            'name': 'Test User',
            'equity': 100000.0,
            'risk_tolerance': 'MODERATE'
        }
        
        # Mock holdings data
        holdings_data = [
            {
                'ticker': 'AAPL',
                'shares_owned': 10,
                'average_cost_basis': 150.0,
                'total_cost': 1500.0,
                'current_value': 1600.0,
                'unrealized_pnl': 100.0,
                'unrealized_pnl_percent': 6.67,
                'last_updated': '2025-01-19T10:00:00Z'
            }
        ]
        
        self.mock_users_repo.get_user.return_value = user_data
        self.mock_holdings_repo.get_holdings.return_value = holdings_data
        
        # Test loading user context
        user_context = self.service.load_user_context('test_user')
        
        assert user_context is not None
        assert user_context.user_id == 'test_user'
        assert user_context.equity == 100000.0
        assert len(user_context.holdings) == 1
        assert 'AAPL' in user_context.holdings
        assert user_context.holdings['AAPL'].shares == 10
        assert user_context.holdings['AAPL'].entry_price == 150.0
        assert user_context.watchlist == ['AAPL']
        assert user_context.risk_per_trade_bps == 100  # MODERATE risk
        assert user_context.max_positions == 10  # MODERATE risk
    
    def test_load_user_context_user_not_found(self):
        """Test user context loading when user not found."""
        self.mock_users_repo.get_user.return_value = None
        
        user_context = self.service.load_user_context('nonexistent_user')
        
        assert user_context is None
    
    def test_load_user_context_no_holdings(self):
        """Test user context loading with no holdings."""
        user_data = {
            'user_id': 'test_user',
            'email': 'test@example.com',
            'name': 'Test User',
            'equity': 100000.0,
            'risk_tolerance': 'HIGH'
        }
        
        self.mock_users_repo.get_user.return_value = user_data
        self.mock_holdings_repo.get_holdings.return_value = []
        
        user_context = self.service.load_user_context('test_user')
        
        assert user_context is not None
        assert user_context.user_id == 'test_user'
        assert len(user_context.holdings) == 0
        assert user_context.watchlist == []
        assert user_context.risk_per_trade_bps == 200  # HIGH risk
        assert user_context.max_positions == 20  # HIGH risk
    
    def test_create_user_success(self):
        """Test successful user creation."""
        user_data = {
            'user_id': 'new_user',
            'email': 'new@example.com',
            'name': 'New User',
            'equity': 50000.0,
            'risk_tolerance': 'LOW'
        }
        
        self.mock_users_repo.create_user.return_value = user_data
        self.mock_users_repo.update_user.return_value = user_data
        
        # Mock load_user_context for the created user
        with patch.object(self.service, 'load_user_context') as mock_load:
            mock_context = Mock(spec=UserContext)
            mock_context.user_id = 'new_user'
            mock_load.return_value = mock_context
            
            user_context = self.service.create_user(
                user_id='new_user',
                email='new@example.com',
                name='New User',
                equity=50000.0,
                risk_tolerance='LOW'
            )
            
            assert user_context is not None
            self.mock_users_repo.create_user.assert_called_once_with(
                'new_user', 'new@example.com', 'New User'
            )
    
    def test_create_user_failure(self):
        """Test user creation failure."""
        self.mock_users_repo.create_user.return_value = None
        
        user_context = self.service.create_user('new_user')
        
        assert user_context is None
    
    def test_update_user_equity_success(self):
        """Test successful equity update."""
        updated_user = {
            'user_id': 'test_user',
            'equity': 150000.0
        }
        
        self.mock_users_repo.update_user.return_value = updated_user
        
        result = self.service.update_user_equity('test_user', 150000.0)
        
        assert result is True
        self.mock_users_repo.update_user.assert_called_once_with(
            'test_user', equity=150000.0
        )
    
    def test_update_user_equity_failure(self):
        """Test equity update failure."""
        self.mock_users_repo.update_user.return_value = None
        
        result = self.service.update_user_equity('test_user', 150000.0)
        
        assert result is False
    
    def test_get_user_summary_success(self):
        """Test successful user summary retrieval."""
        user_data = {
            'user_id': 'test_user',
            'email': 'test@example.com',
            'name': 'Test User',
            'equity': 100000.0,
            'risk_tolerance': 'MODERATE',
            'created_at': '2025-01-19T10:00:00Z',
            'updated_at': '2025-01-19T10:00:00Z'
        }
        
        portfolio_summary = {
            'total_positions': 2,
            'total_value': 5000.0,
            'total_cost': 4500.0,
            'total_pnl': 500.0,
            'total_pnl_percent': 11.11
        }
        
        holdings_data = [
            {'ticker': 'AAPL', 'shares_owned': 10},
            {'ticker': 'MSFT', 'shares_owned': 5}
        ]
        
        self.mock_users_repo.get_user.return_value = user_data
        self.mock_holdings_repo.get_portfolio_value.return_value = portfolio_summary
        self.mock_holdings_repo.get_holdings.return_value = holdings_data
        
        summary = self.service.get_user_summary('test_user')
        
        assert summary is not None
        assert summary['user_id'] == 'test_user'
        assert summary['equity'] == 100000.0
        assert summary['portfolio'] == portfolio_summary
        assert summary['holdings_count'] == 2
    
    def test_get_user_summary_user_not_found(self):
        """Test user summary when user not found."""
        self.mock_users_repo.get_user.return_value = None
        
        summary = self.service.get_user_summary('nonexistent_user')
        
        assert summary is None
    
    def test_risk_per_trade_mapping(self):
        """Test risk per trade basis points mapping."""
        assert self.service._get_risk_per_trade('LOW') == 50
        assert self.service._get_risk_per_trade('MODERATE') == 100
        assert self.service._get_risk_per_trade('HIGH') == 200
        assert self.service._get_risk_per_trade('UNKNOWN') == 100  # Default
    
    def test_max_positions_mapping(self):
        """Test max positions mapping."""
        assert self.service._get_max_positions('LOW') == 5
        assert self.service._get_max_positions('MODERATE') == 10
        assert self.service._get_max_positions('HIGH') == 20
        assert self.service._get_max_positions('UNKNOWN') == 10  # Default

if __name__ == "__main__":
    pytest.main([__file__])
