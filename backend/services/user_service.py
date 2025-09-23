# user_service.py - User management service
import logging
from typing import Optional, Dict, Any
from decimal import Decimal
from datetime import datetime, timezone
from pathlib import Path

from ..repositories.users_repo import UsersRepo
from ..repositories.holdings_repo import HoldingsRepo
from ..repositories.orders_repo import OrdersRepo
from ..strategy.user import UserContext, PositionInfo

logger = logging.getLogger(__name__)

class UserService:
    """Service for user management and context loading."""
    
    def __init__(self, db_path: Optional[str] = None):
        if db_path is None:
            # Default to ../db/portai.db relative to this file
            current_dir = Path(__file__).parent
            db_path = str(current_dir.parent.parent / "db" / "portai.db")
        self.users_repo = UsersRepo(db_path)
        self.holdings_repo = HoldingsRepo(db_path)
        self.orders_repo = OrdersRepo(db_path)
    
    def load_user_context(self, user_id: str) -> Optional[UserContext]:
        """
        Load user context from database.
        
        Args:
            user_id: User identifier
            
        Returns:
            UserContext object or None if user not found
        """
        try:
            # Get user data
            user_data = self.users_repo.get_user(user_id)
            if not user_data:
                logger.warning(f"User not found: {user_id}")
                return None
            
            # Get holdings
            holdings_data = self.holdings_repo.get_holdings(user_id)
            holdings = {}
            
            for holding in holdings_data:
                if holding['shares_owned'] > 0:  # Only include positions with shares
                    ticker = holding['ticker']
                    # Parse the last_updated date if available
                    entry_date = None
                    if holding.get('last_updated'):
                        try:
                            from datetime import datetime
                            entry_date = datetime.fromisoformat(holding['last_updated'].replace('Z', '+00:00'))
                        except (ValueError, AttributeError):
                            entry_date = None
                    
                    holdings[ticker] = PositionInfo(
                        ticker=ticker,
                        shares=int(holding['shares_owned']),
                        entry_price=float(holding['average_cost_basis']),
                        current_price=float(holding['current_value'] / holding['shares_owned']) if holding['current_value'] and holding['shares_owned'] > 0 else float(holding['average_cost_basis']),
                        entry_date=entry_date,
                        highest_close=float(holding['current_value'] or holding['total_cost']),
                        trail_sl=None,  # TODO: Implement trailing stop logic
                        legs=None  # TODO: Load from orders_repo if needed
                    )
            
            # Get watchlist from database
            watchlist_data = self.holdings_repo.get_watchlist(user_id)
            watchlist = [item['ticker'] for item in watchlist_data] if watchlist_data else []
            
            # Create user context
            user_context = UserContext(
                equity=float(user_data.get('equity', 100000.0)),
                holdings=holdings,
                watchlist=watchlist,
                risk_per_trade_bps=self._get_risk_per_trade(user_data.get('risk_tolerance', 'MODERATE')),
                max_positions=self._get_max_positions(user_data.get('risk_tolerance', 'MODERATE'))
            )
            
            logger.info(f"Loaded user context for {user_id}: {len(holdings)} holdings, ${user_context.equity:,.2f} equity")
            return user_context
            
        except Exception as e:
            logger.error(f"Error loading user context for {user_id}: {e}")
            return None
    
    def create_user(self, user_id: str, email: str = None, name: str = None, 
                   equity: float = 100000.0, risk_tolerance: str = 'MODERATE') -> Optional[UserContext]:
        """
        Create a new user and return their context.
        
        Args:
            user_id: User identifier
            email: User email (optional)
            name: User display name (optional)
            equity: Starting equity amount
            risk_tolerance: Risk tolerance level
            
        Returns:
            UserContext object or None if creation failed
        """
        try:
            # Create user in database
            user_data = self.users_repo.create_user(user_id, email, name)
            if not user_data:
                logger.error(f"Failed to create user: {user_id}")
                return None
            
            # Update equity and risk tolerance if provided
            if equity != 100000.0 or risk_tolerance != 'MODERATE':
                self.users_repo.update_user(user_id, equity=equity, risk_tolerance=risk_tolerance)
            
            # Return user context
            return self.load_user_context(user_id)
            
        except Exception as e:
            logger.error(f"Error creating user {user_id}: {e}")
            return None
    
    def update_user_equity(self, user_id: str, new_equity: float) -> bool:
        """
        Update user's available equity.
        
        Args:
            user_id: User identifier
            new_equity: New equity amount
            
        Returns:
            True if successful, False otherwise
        """
        try:
            result = self.users_repo.update_user(user_id, equity=new_equity)
            return result is not None
        except Exception as e:
            logger.error(f"Error updating equity for {user_id}: {e}")
            return False
    
    def get_user_summary(self, user_id: str) -> Optional[Dict[str, Any]]:
        """
        Get user portfolio summary.
        
        Args:
            user_id: User identifier
            
        Returns:
            User summary dictionary or None
        """
        try:
            user_data = self.users_repo.get_user(user_id)
            if not user_data:
                return None
            
            portfolio_summary = self.holdings_repo.get_portfolio_value(user_id)
            holdings = self.holdings_repo.get_holdings(user_id)
            
            return {
                'user_id': user_data['user_id'],
                'email': user_data.get('email'),
                'name': user_data.get('name'),
                'equity': user_data.get('equity'),
                'risk_tolerance': user_data.get('risk_tolerance'),
                'portfolio': portfolio_summary,
                'holdings_count': len(holdings),
                'created_at': user_data.get('created_at'),
                'updated_at': user_data.get('updated_at')
            }
            
        except Exception as e:
            logger.error(f"Error getting user summary for {user_id}: {e}")
            return None
    
    def _get_risk_per_trade(self, risk_tolerance: str) -> int:
        """Get risk per trade in basis points based on risk tolerance."""
        risk_map = {
            'LOW': 50,      # 0.5%
            'MODERATE': 100, # 1.0%
            'HIGH': 200     # 2.0%
        }
        return risk_map.get(risk_tolerance, 100)
    
    def _get_max_positions(self, risk_tolerance: str) -> int:
        """Get maximum number of positions based on risk tolerance."""
        position_map = {
            'LOW': 5,
            'MODERATE': 10,
            'HIGH': 20
        }
        return position_map.get(risk_tolerance, 10)
