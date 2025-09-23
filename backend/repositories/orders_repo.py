# orders_repo.py - Orders repository
import sqlite3
from typing import Optional, Dict, Any, List
from decimal import Decimal
from datetime import datetime, timezone
from .base import BaseRepository

class OrdersRepo(BaseRepository):
    """Repository for order management."""
    
    def create_order(self, user_id: str, ticker: str, transaction_type: str,
                    shares: Decimal, price_per_share: Decimal, fees: Decimal = Decimal('0'),
                    notes: str = None) -> Optional[Dict[str, Any]]:
        """
        Create a new order/transaction.
        
        Args:
            user_id: User identifier
            ticker: Stock ticker symbol
            transaction_type: 'BUY', 'SELL', 'DIVIDEND', 'SPLIT'
            shares: Number of shares
            price_per_share: Price per share
            fees: Transaction fees
            notes: Optional notes
            
        Returns:
            Order data dictionary or None
        """
        total_amount = shares * price_per_share + fees
        
        query = """
            INSERT INTO portfolio_tx 
            (user_id, ticker, transaction_type, shares, price_per_share,
             total_amount, fees, transaction_date, notes, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        
        now = datetime.now(timezone.utc)
        params = (
            user_id, ticker, transaction_type, float(shares), float(price_per_share),
            float(total_amount), float(fees), now, notes, now
        )
        
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(query, params)
                conn.commit()
                
                # Get the created order
                return self.get_order(cursor.lastrowid)
        except sqlite3.Error as e:
            logger.error(f"Error creating order: {e}")
            return None
    
    def get_order(self, order_id: int) -> Optional[Dict[str, Any]]:
        """
        Get order by ID.
        
        Args:
            order_id: Order identifier
            
        Returns:
            Order data dictionary or None
        """
        query = """
            SELECT id, user_id, ticker, transaction_type, shares, price_per_share,
                   total_amount, fees, transaction_date, notes, created_at
            FROM portfolio_tx
            WHERE id = ?
        """
        
        return self.execute_query(query, (order_id,), fetch="one")
    
    def get_user_orders(self, user_id: str, ticker: str = None, 
                       limit: int = 100, offset: int = 0) -> List[Dict[str, Any]]:
        """
        Get orders for a user with optional filtering.
        
        Args:
            user_id: User identifier
            ticker: Optional ticker filter
            limit: Maximum number of orders to return
            offset: Number of orders to skip
            
        Returns:
            List of order data dictionaries
        """
        query = """
            SELECT id, user_id, ticker, transaction_type, shares, price_per_share,
                   total_amount, fees, transaction_date, notes, created_at
            FROM portfolio_tx
            WHERE user_id = ?
        """
        
        params = [user_id]
        
        if ticker:
            query += " AND ticker = ?"
            params.append(ticker)
        
        query += " ORDER BY transaction_date DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        
        return self.execute_query(query, tuple(params), fetch="all")
    
    def get_trade_legs(self, user_id: str, ticker: str) -> List[Dict[str, Any]]:
        """
        Get trade legs for a specific ticker.
        
        Args:
            user_id: User identifier
            ticker: Stock ticker symbol
            
        Returns:
            List of trade leg dictionaries
        """
        query = """
            SELECT id, transaction_type, shares, price_per_share, total_amount,
                   fees, transaction_date, notes
            FROM portfolio_tx
            WHERE user_id = ? AND ticker = ?
            ORDER BY transaction_date ASC
        """
        
        return self.execute_query(query, (user_id, ticker), fetch="all")
    
    def calculate_position_summary(self, user_id: str, ticker: str) -> Dict[str, Any]:
        """
        Calculate position summary from trade history.
        
        Args:
            user_id: User identifier
            ticker: Stock ticker symbol
            
        Returns:
            Position summary dictionary
        """
        query = """
            SELECT 
                SUM(CASE WHEN transaction_type = 'BUY' THEN shares ELSE 0 END) as total_bought,
                SUM(CASE WHEN transaction_type = 'SELL' THEN shares ELSE 0 END) as total_sold,
                SUM(CASE WHEN transaction_type = 'BUY' THEN total_amount ELSE 0 END) as total_buy_cost,
                SUM(CASE WHEN transaction_type = 'SELL' THEN total_amount ELSE 0 END) as total_sell_proceeds,
                SUM(fees) as total_fees,
                MIN(transaction_date) as first_trade_date,
                MAX(transaction_date) as last_trade_date
            FROM portfolio_tx
            WHERE user_id = ? AND ticker = ?
        """
        
        result = self.execute_query(query, (user_id, ticker), fetch="one")
        
        if result:
            total_bought = Decimal(str(result.get('total_bought', 0) or 0))
            total_sold = Decimal(str(result.get('total_sold', 0) or 0))
            total_buy_cost = Decimal(str(result.get('total_buy_cost', 0) or 0))
            total_sell_proceeds = Decimal(str(result.get('total_sell_proceeds', 0) or 0))
            total_fees = Decimal(str(result.get('total_fees', 0) or 0))
            
            net_shares = total_bought - total_sold
            net_cost = total_buy_cost - total_sell_proceeds + total_fees
            
            avg_cost = net_cost / net_shares if net_shares != 0 else Decimal('0')
            
            return {
                'net_shares': float(net_shares),
                'net_cost': float(net_cost),
                'average_cost': float(avg_cost),
                'total_bought': float(total_bought),
                'total_sold': float(total_sold),
                'total_fees': float(total_fees),
                'first_trade_date': result.get('first_trade_date'),
                'last_trade_date': result.get('last_trade_date')
            }
        
        return {
            'net_shares': 0,
            'net_cost': 0,
            'average_cost': 0,
            'total_bought': 0,
            'total_sold': 0,
            'total_fees': 0,
            'first_trade_date': None,
            'last_trade_date': None
        }
    
    def delete_order(self, order_id: int) -> bool:
        """
        Delete an order.
        
        Args:
            order_id: Order identifier
            
        Returns:
            True if deleted, False otherwise
        """
        query = "DELETE FROM portfolio_tx WHERE id = ?"
        
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(query, (order_id,))
                conn.commit()
                return cursor.rowcount > 0
        except sqlite3.Error as e:
            logger.error(f"Error deleting order: {e}")
            return False
