# users_repo.py - User repository
import sqlite3
from typing import Optional, Dict, Any
from datetime import datetime, timezone
from .base import BaseRepository

class UsersRepo(BaseRepository):
    """Repository for user management."""
    
    def create_user(self, user_id: str, email: str = None, name: str = None) -> Dict[str, Any]:
        """
        Create a new user.
        
        Args:
            user_id: Unique user identifier
            email: User email (optional)
            name: User display name (optional)
            
        Returns:
            User data dictionary
        """
        query = """
            INSERT INTO users (user_id, email, name, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?)
        """
        
        now = datetime.now(timezone.utc)
        params = (user_id, email, name, now, now)
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            try:
                cursor.execute(query, params)
                conn.commit()
                return self.get_user(user_id)
            except sqlite3.IntegrityError:
                # User already exists
                return self.get_user(user_id)
    
    def get_user(self, user_id: str) -> Optional[Dict[str, Any]]:
        """
        Get user by ID.
        
        Args:
            user_id: User identifier
            
        Returns:
            User data dictionary or None
        """
        query = """
            SELECT user_id, email, name, equity, risk_tolerance, 
                   created_at, updated_at
            FROM users 
            WHERE user_id = ?
        """
        
        return self.execute_query(query, (user_id,), fetch="one")
    
    def update_user(self, user_id: str, **kwargs) -> Optional[Dict[str, Any]]:
        """
        Update user data.
        
        Args:
            user_id: User identifier
            **kwargs: Fields to update
            
        Returns:
            Updated user data or None
        """
        if not kwargs:
            return self.get_user(user_id)
        
        # Build dynamic update query
        set_clauses = []
        params = []
        
        allowed_fields = ['email', 'name', 'equity', 'risk_tolerance']
        for field, value in kwargs.items():
            if field in allowed_fields:
                set_clauses.append(f"{field} = ?")
                params.append(value)
        
        if not set_clauses:
            return self.get_user(user_id)
        
        params.append(datetime.now(timezone.utc))  # updated_at
        params.append(user_id)
        
        query = f"""
            UPDATE users 
            SET {', '.join(set_clauses)}, updated_at = ?
            WHERE user_id = ?
        """
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            conn.commit()
            
            if cursor.rowcount > 0:
                return self.get_user(user_id)
            return None
    
    def delete_user(self, user_id: str) -> bool:
        """
        Delete user and all associated data.
        
        Args:
            user_id: User identifier
            
        Returns:
            True if deleted, False otherwise
        """
        queries = [
            ("DELETE FROM portfolio_tx WHERE user_id = ?", (user_id,)),
            ("DELETE FROM portfolio_positions WHERE user_id = ?", (user_id,)),
            ("DELETE FROM user_logs WHERE user_id = ?", (user_id,)),
            ("DELETE FROM users WHERE user_id = ?", (user_id,))
        ]
        
        try:
            self.execute_transaction(queries)
            return True
        except Exception as e:
            logger.error(f"Error deleting user {user_id}: {e}")
            return False
    
    def list_users(self, limit: int = 100, offset: int = 0) -> list[Dict[str, Any]]:
        """
        List users with pagination.
        
        Args:
            limit: Maximum number of users to return
            offset: Number of users to skip
            
        Returns:
            List of user data dictionaries
        """
        query = """
            SELECT user_id, email, name, equity, risk_tolerance,
                   created_at, updated_at
            FROM users
            ORDER BY created_at DESC
            LIMIT ? OFFSET ?
        """
        
        return self.execute_query(query, (limit, offset), fetch="all")
    
    def user_exists(self, user_id: str) -> bool:
        """
        Check if user exists.
        
        Args:
            user_id: User identifier
            
        Returns:
            True if user exists, False otherwise
        """
        query = "SELECT 1 FROM users WHERE user_id = ?"
        result = self.execute_query(query, (user_id,), fetch="one")
        return result is not None
