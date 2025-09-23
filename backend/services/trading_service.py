# trading_service.py - Trading service for order execution
import logging
from typing import Optional, Dict, Any, List
from decimal import Decimal
from datetime import datetime, timezone
from pathlib import Path

from ..repositories.users_repo import UsersRepo
from ..repositories.holdings_repo import HoldingsRepo
from ..repositories.orders_repo import OrdersRepo
from ..strategy.types import TradePlan, TradeLeg

logger = logging.getLogger(__name__)

class TradingService:
    """Service for executing trades and managing orders."""
    
    def __init__(self, db_path: Optional[str] = None):
        if db_path is None:
            # Default to ../db/portai.db relative to this file
            current_dir = Path(__file__).parent
            db_path = str(current_dir.parent.parent / "db" / "portai.db")
        self.users_repo = UsersRepo(db_path)
        self.holdings_repo = HoldingsRepo(db_path)
        self.orders_repo = OrdersRepo(db_path)
    
    def place_order(self, user_id: str, ticker: str, side: str, qty: int, 
                   price: Decimal, fees: Decimal = Decimal('1.00')) -> Optional[Dict[str, Any]]:
        """
        Place an order and update holdings atomically.
        
        Args:
            user_id: User identifier
            ticker: Stock ticker symbol
            side: 'BUY' or 'SELL'
            qty: Number of shares
            price: Price per share
            fees: Transaction fees
            
        Returns:
            Order data dictionary or None if failed
        """
        try:
            # Validate user exists
            if not self.users_repo.user_exists(user_id):
                logger.error(f"User not found: {user_id}")
                return None
            
            # Validate side
            if side not in ['BUY', 'SELL']:
                logger.error(f"Invalid side: {side}")
                return None
            
            # Validate qty
            if qty <= 0:
                logger.error(f"Invalid quantity: {qty}")
                return None
            
            # Get current holding
            current_holding = self.holdings_repo.get_holding(user_id, ticker)
            current_shares = Decimal(str(current_holding['shares_owned'])) if current_holding else Decimal('0')
            
            # Validate sell order
            if side == 'SELL' and current_shares < qty:
                logger.error(f"Insufficient shares to sell: {current_shares} < {qty}")
                return None
            
            # Create order
            order = self.orders_repo.create_order(
                user_id=user_id,
                ticker=ticker,
                transaction_type=side,
                shares=Decimal(str(qty)),
                price_per_share=price,
                fees=fees,
                notes=f"Order placed at {datetime.now(timezone.utc)}"
            )
            
            if not order:
                logger.error("Failed to create order")
                return None
            
            # Update holdings
            if side == 'BUY':
                new_shares = current_shares + qty
                new_avg_cost = self.holdings_repo.calculate_average_cost(
                    user_id, ticker, Decimal(str(qty)), price
                )
            else:  # SELL
                new_shares = current_shares - qty
                # For sells, keep the same average cost
                new_avg_cost = Decimal(str(current_holding['average_cost_basis'])) if current_holding else price
            
            # Update or remove holding
            if new_shares > 0:
                success = self.holdings_repo.update_holding(
                    user_id, ticker, new_shares, new_avg_cost
                )
            else:
                success = self.holdings_repo.remove_holding(user_id, ticker)
            
            if not success:
                logger.error("Failed to update holdings")
                # TODO: Consider rollback strategy
                return None
            
            logger.info(f"Order executed: {user_id} {side} {qty} {ticker} @ {price}")
            return order
            
        except Exception as e:
            logger.error(f"Error placing order: {e}")
            return None
    
    def close_position(self, user_id: str, ticker: str, 
                      current_price: Decimal, fees: Decimal = Decimal('1.00')) -> Optional[Dict[str, Any]]:
        """
        Close an entire position.
        
        Args:
            user_id: User identifier
            ticker: Stock ticker symbol
            current_price: Current market price
            fees: Transaction fees
            
        Returns:
            Order data dictionary or None if failed
        """
        try:
            # Get current holding
            holding = self.holdings_repo.get_holding(user_id, ticker)
            if not holding or holding['shares_owned'] <= 0:
                logger.warning(f"No position to close for {user_id}:{ticker}")
                return None
            
            shares_to_sell = int(holding['shares_owned'])
            
            # Place sell order for all shares
            order = self.place_order(user_id, ticker, 'SELL', shares_to_sell, current_price, fees)
            
            if order:
                logger.info(f"Position closed: {user_id} {shares_to_sell} {ticker} @ {current_price}")
            
            return order
            
        except Exception as e:
            logger.error(f"Error closing position: {e}")
            return None
    
    def get_trade_legs(self, user_id: str, ticker: str) -> List[Dict[str, Any]]:
        """
        Get trade legs for a specific ticker.
        
        Args:
            user_id: User identifier
            ticker: Stock ticker symbol
            
        Returns:
            List of trade leg dictionaries
        """
        try:
            return self.orders_repo.get_trade_legs(user_id, ticker)
        except Exception as e:
            logger.error(f"Error getting trade legs: {e}")
            return []
    
    def get_position_summary(self, user_id: str, ticker: str) -> Optional[Dict[str, Any]]:
        """
        Get position summary including trade history.
        
        Args:
            user_id: User identifier
            ticker: Stock ticker symbol
            
        Returns:
            Position summary dictionary or None
        """
        try:
            # Get current holding
            holding = self.holdings_repo.get_holding(user_id, ticker)
            if not holding:
                return None
            
            # Get trade history
            trade_history = self.orders_repo.get_trade_legs(user_id, ticker)
            
            # Get position summary from orders
            order_summary = self.orders_repo.calculate_position_summary(user_id, ticker)
            
            return {
                'ticker': ticker,
                'current_holding': holding,
                'trade_history': trade_history,
                'position_summary': order_summary
            }
            
        except Exception as e:
            logger.error(f"Error getting position summary: {e}")
            return None
    
    def calculate_unrealized_pnl(self, user_id: str, ticker: str, current_price: Decimal) -> Optional[Dict[str, Any]]:
        """
        Calculate unrealized P&L for a position.
        
        Args:
            user_id: User identifier
            ticker: Stock ticker symbol
            current_price: Current market price
            
        Returns:
            P&L calculation dictionary or None
        """
        try:
            holding = self.holdings_repo.get_holding(user_id, ticker)
            if not holding or holding['shares_owned'] <= 0:
                return None
            
            shares = Decimal(str(holding['shares_owned']))
            avg_cost = Decimal(str(holding['average_cost_basis']))
            total_cost = shares * avg_cost
            current_value = shares * current_price
            
            unrealized_pnl = current_value - total_cost
            unrealized_pnl_percent = (unrealized_pnl / total_cost * 100) if total_cost != 0 else 0
            
            return {
                'ticker': ticker,
                'shares': float(shares),
                'average_cost': float(avg_cost),
                'total_cost': float(total_cost),
                'current_price': float(current_price),
                'current_value': float(current_value),
                'unrealized_pnl': float(unrealized_pnl),
                'unrealized_pnl_percent': float(unrealized_pnl_percent)
            }
            
        except Exception as e:
            logger.error(f"Error calculating unrealized P&L: {e}")
            return None
    
    def execute_trade(self, user_id: str, action: str, ticker: str, 
                     quantity: int = 1, price: Optional[Decimal] = None) -> Dict[str, Any]:
        """
        Execute a trade based on action and ticker.
        This method provides a simplified interface for trade execution.
        
        Args:
            user_id: User identifier
            action: Trade action ('BUY', 'SELL', 'CLOSE')
            ticker: Stock ticker symbol
            quantity: Number of shares (default 1)
            price: Optional price (will fetch current price if not provided)
            
        Returns:
            Dictionary with trade execution result
        """
        try:
            from ..data.price_adapter import PriceFetcherAdapter
            
            # Validate action
            if action not in ['BUY', 'SELL', 'CLOSE']:
                return {
                    'success': False,
                    'error': f'Invalid action: {action}. Must be BUY, SELL, or CLOSE'
                }
            
            # Get current price if not provided
            if price is None:
                price_adapter = PriceFetcherAdapter()
                price_data = price_adapter.load_single_df(ticker)
                if price_data is None or price_data.empty:
                    return {
                        'success': False,
                        'error': f'Could not fetch current price for {ticker}'
                    }
                current_price = Decimal(str(price_data['close'].iloc[-1]))
            else:
                current_price = price
            
            # Execute the trade
            if action == 'CLOSE':
                order = self.close_position(user_id, ticker, current_price)
            else:
                order = self.place_order(user_id, ticker, action, quantity, current_price)
            
            if order:
                # Remove from watchlist if it was a BUY order
                if action == 'BUY':
                    self._remove_from_watchlist(user_id, ticker)
                
                return {
                    'success': True,
                    'order': order,
                    'action': action,
                    'ticker': ticker,
                    'quantity': quantity,
                    'price': float(current_price),
                    'message': f'Successfully executed {action} order for {quantity} shares of {ticker} at ${current_price:.2f}'
                }
            else:
                return {
                    'success': False,
                    'error': f'Failed to execute {action} order for {ticker}'
                }
                
        except Exception as e:
            logger.error(f"Error executing trade: {e}")
            return {
                'success': False,
                'error': f'Error executing trade: {str(e)}'
            }
    
    def _remove_from_watchlist(self, user_id: str, ticker: str) -> bool:
        """
        Remove a ticker from user's watchlist.
        
        Args:
            user_id: User identifier
            ticker: Stock ticker to remove
            
        Returns:
            True if removed successfully, False otherwise
        """
        try:
            # Get database connection
            with self.holdings_repo.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "DELETE FROM user_watchlist WHERE user_id = ? AND ticker = ?",
                    (user_id, ticker)
                )
                conn.commit()
                logger.info(f"Removed {ticker} from {user_id}'s watchlist")
                return True
        except Exception as e:
            logger.error(f"Error removing {ticker} from watchlist: {e}")
            return False
    
    def get_order_history(self, user_id: str, ticker: str = None, 
                         limit: int = 100) -> List[Dict[str, Any]]:
        """
        Get order history for a user.
        
        Args:
            user_id: User identifier
            ticker: Optional ticker filter
            limit: Maximum number of orders to return
            
        Returns:
            List of order dictionaries
        """
        try:
            return self.orders_repo.get_user_orders(user_id, ticker, limit)
        except Exception as e:
            logger.error(f"Error getting order history: {e}")
            return []
