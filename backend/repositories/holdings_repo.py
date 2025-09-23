# holdings_repo.py - Holdings repository
import sqlite3
from typing import Optional, Dict, Any, List
from decimal import Decimal
from datetime import datetime, timezone
from .base import BaseRepository

class HoldingsRepo(BaseRepository):
    """Repository for portfolio holdings management."""
    
    def get_holdings(self, user_id: str) -> List[Dict[str, Any]]:
        """
        Get all holdings for a user.
        
        Args:
            user_id: User identifier
            
        Returns:
            List of holdings data dictionaries
        """
        query = """
            SELECT p.user_id, p.ticker, s.company_name, p.shares_owned,
                   p.average_cost_basis, p.total_cost, p.current_value,
                   p.unrealized_pnl, p.unrealized_pnl_percent, p.last_updated
            FROM portfolio_positions p
            LEFT JOIN stock_symbols s ON p.ticker = s.ticker
            WHERE p.user_id = ? AND p.shares_owned > 0
            ORDER BY p.current_value DESC
        """
        
        return self.execute_query(query, (user_id,), fetch="all")
    
    def get_holding(self, user_id: str, ticker: str) -> Optional[Dict[str, Any]]:
        """
        Get specific holding for a user.
        
        Args:
            user_id: User identifier
            ticker: Stock ticker symbol
            
        Returns:
            Holding data dictionary or None
        """
        query = """
            SELECT p.user_id, p.ticker, s.company_name, p.shares_owned,
                   p.average_cost_basis, p.total_cost, p.current_value,
                   p.unrealized_pnl, p.unrealized_pnl_percent, p.last_updated
            FROM portfolio_positions p
            LEFT JOIN stock_symbols s ON p.ticker = s.ticker
            WHERE p.user_id = ? AND p.ticker = ?
        """
        
        return self.execute_query(query, (user_id, ticker), fetch="one")
    
    def update_holding(self, user_id: str, ticker: str, shares: Decimal, 
                      average_cost: Decimal, current_price: Decimal = None) -> bool:
        """
        Update or create a holding position.
        
        Args:
            user_id: User identifier
            ticker: Stock ticker symbol
            shares: Number of shares (can be negative for short positions)
            average_cost: Average cost per share
            current_price: Current market price (optional)
            
        Returns:
            True if successful, False otherwise
        """
        total_cost = shares * average_cost
        
        if current_price is None:
            current_value = None
            unrealized_pnl = None
            unrealized_pnl_percent = None
        else:
            current_value = shares * current_price
            unrealized_pnl = current_value - total_cost
            unrealized_pnl_percent = (unrealized_pnl / total_cost * 100) if total_cost != 0 else 0
        
        query = """
            INSERT OR REPLACE INTO portfolio_positions 
            (user_id, ticker, shares_owned, average_cost_basis, total_cost,
             current_value, unrealized_pnl, unrealized_pnl_percent, last_updated)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        
        params = (
            user_id, ticker, float(shares), float(average_cost), float(total_cost),
            float(current_value) if current_value else None,
            float(unrealized_pnl) if unrealized_pnl else None,
            float(unrealized_pnl_percent) if unrealized_pnl_percent else None,
            datetime.now(timezone.utc)
        )
        
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(query, params)
                conn.commit()
                return True
        except sqlite3.Error as e:
            logger.error(f"Error updating holding: {e}")
            return False
    
    def remove_holding(self, user_id: str, ticker: str) -> bool:
        """
        Remove a holding (set shares to 0).
        
        Args:
            user_id: User identifier
            ticker: Stock ticker symbol
            
        Returns:
            True if successful, False otherwise
        """
        query = """
            UPDATE portfolio_positions 
            SET shares_owned = 0, last_updated = ?
            WHERE user_id = ? AND ticker = ?
        """
        
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(query, (datetime.now(timezone.utc), user_id, ticker))
                conn.commit()
                return cursor.rowcount > 0
        except sqlite3.Error as e:
            logger.error(f"Error removing holding: {e}")
            return False
    
    def get_portfolio_value(self, user_id: str) -> Dict[str, Any]:
        """
        Get total portfolio value and summary.
        
        Args:
            user_id: User identifier
            
        Returns:
            Portfolio summary dictionary
        """
        query = """
            SELECT 
                COUNT(*) as total_positions,
                SUM(CASE WHEN shares_owned > 0 THEN current_value ELSE 0 END) as total_value,
                SUM(CASE WHEN shares_owned > 0 THEN unrealized_pnl ELSE 0 END) as total_pnl,
                SUM(CASE WHEN shares_owned > 0 THEN total_cost ELSE 0 END) as total_cost
            FROM portfolio_positions 
            WHERE user_id = ? AND shares_owned > 0
        """
        
        result = self.execute_query(query, (user_id,), fetch="one")
        
        if result:
            total_cost = result.get('total_cost', 0) or 0
            total_pnl = result.get('total_pnl', 0) or 0
            total_pnl_percent = (total_pnl / total_cost * 100) if total_cost != 0 else 0
            
            return {
                'total_positions': result.get('total_positions', 0),
                'total_value': result.get('total_value', 0),
                'total_cost': total_cost,
                'total_pnl': total_pnl,
                'total_pnl_percent': total_pnl_percent
            }
        
        return {
            'total_positions': 0,
            'total_value': 0,
            'total_cost': 0,
            'total_pnl': 0,
            'total_pnl_percent': 0
        }
    
    def calculate_average_cost(self, user_id: str, ticker: str, 
                             new_shares: Decimal, new_price: Decimal) -> Decimal:
        """
        Calculate new average cost after adding shares.
        
        Args:
            user_id: User identifier
            ticker: Stock ticker symbol
            new_shares: Number of new shares to add
            new_price: Price per share for new shares
            
        Returns:
            New average cost per share
        """
        current_holding = self.get_holding(user_id, ticker)
        
        if not current_holding or current_holding['shares_owned'] == 0:
            return new_price
        
        current_shares = Decimal(str(current_holding['shares_owned']))
        current_avg_cost = Decimal(str(current_holding['average_cost_basis']))
        
        total_shares = current_shares + new_shares
        total_cost = (current_shares * current_avg_cost) + (new_shares * new_price)
        
        return total_cost / total_shares if total_shares != 0 else new_price
    
    def get_watchlist(self, user_id: str) -> List[Dict[str, Any]]:
        """
        Get user's watchlist.
        
        Args:
            user_id: User identifier
            
        Returns:
            List of watchlist items
        """
        query = """
            SELECT w.user_id, w.ticker, s.company_name, w.added_at
            FROM user_watchlist w
            LEFT JOIN stock_symbols s ON w.ticker = s.ticker
            WHERE w.user_id = ?
            ORDER BY w.added_at DESC
        """
        
        return self.execute_query(query, (user_id,), fetch="all")
