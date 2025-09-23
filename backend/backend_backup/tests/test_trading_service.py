# test_trading_service.py - Unit tests for TradingService
import pytest
import sys
import os
from unittest.mock import Mock, patch
from decimal import Decimal
from datetime import datetime, timezone

# Add backend to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.trading_service import TradingService

class TestTradingService:
    """Test cases for TradingService."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.mock_users_repo = Mock()
        self.mock_holdings_repo = Mock()
        self.mock_orders_repo = Mock()
        
        # Create service with mocked repos
        with patch('services.trading_service.UsersRepo', return_value=self.mock_users_repo), \
             patch('services.trading_service.HoldingsRepo', return_value=self.mock_holdings_repo), \
             patch('services.trading_service.OrdersRepo', return_value=self.mock_orders_repo):
            self.service = TradingService()
    
    def test_place_order_buy_success(self):
        """Test successful buy order placement."""
        # Mock user exists
        self.mock_users_repo.user_exists.return_value = True
        
        # Mock no existing holding
        self.mock_holdings_repo.get_holding.return_value = None
        
        # Mock order creation
        order_data = {
            'id': 1,
            'user_id': 'test_user',
            'ticker': 'AAPL',
            'transaction_type': 'BUY',
            'shares': 10.0,
            'price_per_share': 150.0,
            'total_amount': 1501.0,
            'fees': 1.0,
            'transaction_date': datetime.now(timezone.utc),
            'notes': 'Order placed',
            'created_at': datetime.now(timezone.utc)
        }
        self.mock_orders_repo.create_order.return_value = order_data
        
        # Mock holdings update
        self.mock_holdings_repo.update_holding.return_value = True
        
        result = self.service.place_order(
            user_id='test_user',
            ticker='AAPL',
            side='BUY',
            qty=10,
            price=Decimal('150.0'),
            fees=Decimal('1.0')
        )
        
        assert result is not None
        assert result['ticker'] == 'AAPL'
        assert result['transaction_type'] == 'BUY'
        assert result['shares'] == 10.0
        assert result['price_per_share'] == 150.0
        
        # Verify calls
        self.mock_users_repo.user_exists.assert_called_once_with('test_user')
        self.mock_holdings_repo.get_holding.assert_called_once_with('test_user', 'AAPL')
        self.mock_orders_repo.create_order.assert_called_once()
        self.mock_holdings_repo.update_holding.assert_called_once_with(
            'test_user', 'AAPL', Decimal('10'), Decimal('150.0')
        )
    
    def test_place_order_sell_success(self):
        """Test successful sell order placement."""
        # Mock user exists
        self.mock_users_repo.user_exists.return_value = True
        
        # Mock existing holding
        existing_holding = {
            'shares_owned': 20,
            'average_cost_basis': 140.0
        }
        self.mock_holdings_repo.get_holding.return_value = existing_holding
        
        # Mock order creation
        order_data = {
            'id': 2,
            'user_id': 'test_user',
            'ticker': 'AAPL',
            'transaction_type': 'SELL',
            'shares': 10.0,
            'price_per_share': 160.0,
            'total_amount': 1599.0,
            'fees': 1.0,
            'transaction_date': datetime.now(timezone.utc),
            'notes': 'Order placed',
            'created_at': datetime.now(timezone.utc)
        }
        self.mock_orders_repo.create_order.return_value = order_data
        
        # Mock holdings update
        self.mock_holdings_repo.update_holding.return_value = True
        
        result = self.service.place_order(
            user_id='test_user',
            ticker='AAPL',
            side='SELL',
            qty=10,
            price=Decimal('160.0'),
            fees=Decimal('1.0')
        )
        
        assert result is not None
        assert result['ticker'] == 'AAPL'
        assert result['transaction_type'] == 'SELL'
        assert result['shares'] == 10.0
        
        # Verify holdings update with remaining shares
        self.mock_holdings_repo.update_holding.assert_called_once_with(
            'test_user', 'AAPL', Decimal('10'), Decimal('140.0')  # 20 - 10 = 10 shares
        )
    
    def test_place_order_user_not_found(self):
        """Test order placement when user not found."""
        self.mock_users_repo.user_exists.return_value = False
        
        result = self.service.place_order(
            user_id='nonexistent_user',
            ticker='AAPL',
            side='BUY',
            qty=10,
            price=Decimal('150.0')
        )
        
        assert result is None
    
    def test_place_order_insufficient_shares(self):
        """Test sell order with insufficient shares."""
        # Mock user exists
        self.mock_users_repo.user_exists.return_value = True
        
        # Mock existing holding with fewer shares
        existing_holding = {
            'shares_owned': 5,  # Only 5 shares
            'average_cost_basis': 140.0
        }
        self.mock_holdings_repo.get_holding.return_value = existing_holding
        
        result = self.service.place_order(
            user_id='test_user',
            ticker='AAPL',
            side='SELL',
            qty=10,  # Trying to sell 10 shares
            price=Decimal('160.0')
        )
        
        assert result is None
    
    def test_place_order_invalid_side(self):
        """Test order placement with invalid side."""
        self.mock_users_repo.user_exists.return_value = True
        
        result = self.service.place_order(
            user_id='test_user',
            ticker='AAPL',
            side='INVALID',
            qty=10,
            price=Decimal('150.0')
        )
        
        assert result is None
    
    def test_close_position_success(self):
        """Test successful position closure."""
        # Mock existing holding
        holding = {
            'shares_owned': 15,
            'average_cost_basis': 140.0
        }
        self.mock_holdings_repo.get_holding.return_value = holding
        
        # Mock place_order call
        with patch.object(self.service, 'place_order') as mock_place_order:
            mock_place_order.return_value = {'id': 1, 'ticker': 'AAPL'}
            
            result = self.service.close_position(
                user_id='test_user',
                ticker='AAPL',
                current_price=Decimal('160.0')
            )
            
            assert result is not None
            mock_place_order.assert_called_once_with(
                'test_user', 'AAPL', 'SELL', 15, Decimal('160.0'), Decimal('1.0')
            )
    
    def test_close_position_no_position(self):
        """Test position closure when no position exists."""
        self.mock_holdings_repo.get_holding.return_value = None
        
        result = self.service.close_position(
            user_id='test_user',
            ticker='AAPL',
            current_price=Decimal('160.0')
        )
        
        assert result is None
    
    def test_get_trade_legs_success(self):
        """Test successful trade legs retrieval."""
        trade_legs = [
            {
                'id': 1,
                'transaction_type': 'BUY',
                'shares': 10.0,
                'price_per_share': 150.0,
                'total_amount': 1500.0,
                'fees': 1.0,
                'transaction_date': datetime.now(timezone.utc),
                'notes': 'Buy order'
            },
            {
                'id': 2,
                'transaction_type': 'SELL',
                'shares': 5.0,
                'price_per_share': 160.0,
                'total_amount': 799.0,
                'fees': 1.0,
                'transaction_date': datetime.now(timezone.utc),
                'notes': 'Sell order'
            }
        ]
        
        self.mock_orders_repo.get_trade_legs.return_value = trade_legs
        
        result = self.service.get_trade_legs('test_user', 'AAPL')
        
        assert len(result) == 2
        assert result[0]['transaction_type'] == 'BUY'
        assert result[1]['transaction_type'] == 'SELL'
        self.mock_orders_repo.get_trade_legs.assert_called_once_with('test_user', 'AAPL')
    
    def test_get_position_summary_success(self):
        """Test successful position summary retrieval."""
        holding = {
            'ticker': 'AAPL',
            'shares_owned': 10,
            'average_cost_basis': 150.0,
            'total_cost': 1500.0,
            'current_value': 1600.0,
            'unrealized_pnl': 100.0,
            'unrealized_pnl_percent': 6.67
        }
        
        trade_history = [
            {'id': 1, 'transaction_type': 'BUY', 'shares': 10.0, 'price_per_share': 150.0}
        ]
        
        position_summary = {
            'net_shares': 10.0,
            'net_cost': 1500.0,
            'average_cost': 150.0
        }
        
        self.mock_holdings_repo.get_holding.return_value = holding
        self.mock_orders_repo.get_trade_legs.return_value = trade_history
        self.mock_orders_repo.calculate_position_summary.return_value = position_summary
        
        result = self.service.get_position_summary('test_user', 'AAPL')
        
        assert result is not None
        assert result['ticker'] == 'AAPL'
        assert result['current_holding'] == holding
        assert result['trade_history'] == trade_history
        assert result['position_summary'] == position_summary
    
    def test_calculate_unrealized_pnl_success(self):
        """Test successful unrealized P&L calculation."""
        holding = {
            'shares_owned': 10,
            'average_cost_basis': 150.0
        }
        
        self.mock_holdings_repo.get_holding.return_value = holding
        
        result = self.service.calculate_unrealized_pnl(
            user_id='test_user',
            ticker='AAPL',
            current_price=Decimal('160.0')
        )
        
        assert result is not None
        assert result['ticker'] == 'AAPL'
        assert result['shares'] == 10
        assert result['average_cost'] == 150.0
        assert result['current_price'] == 160.0
        assert result['current_value'] == 1600.0  # 10 * 160
        assert result['unrealized_pnl'] == 100.0  # 1600 - 1500
        assert result['unrealized_pnl_percent'] == 6.67  # 100/1500 * 100
    
    def test_calculate_unrealized_pnl_no_position(self):
        """Test unrealized P&L calculation with no position."""
        self.mock_holdings_repo.get_holding.return_value = None
        
        result = self.service.calculate_unrealized_pnl(
            user_id='test_user',
            ticker='AAPL',
            current_price=Decimal('160.0')
        )
        
        assert result is None
    
    def test_get_order_history_success(self):
        """Test successful order history retrieval."""
        orders = [
            {
                'id': 1,
                'user_id': 'test_user',
                'ticker': 'AAPL',
                'transaction_type': 'BUY',
                'shares': 10.0,
                'price_per_share': 150.0,
                'total_amount': 1500.0,
                'fees': 1.0,
                'transaction_date': datetime.now(timezone.utc),
                'notes': 'Buy order',
                'created_at': datetime.now(timezone.utc)
            }
        ]
        
        self.mock_orders_repo.get_user_orders.return_value = orders
        
        result = self.service.get_order_history('test_user', ticker='AAPL', limit=50)
        
        assert len(result) == 1
        assert result[0]['ticker'] == 'AAPL'
        assert result[0]['transaction_type'] == 'BUY'
        self.mock_orders_repo.get_user_orders.assert_called_once_with('test_user', 'AAPL', 50)

if __name__ == "__main__":
    pytest.main([__file__])
