# base.py - Base repository class
import sqlite3
import logging
from typing import Optional, Dict, Any, List
from contextlib import contextmanager
from decimal import Decimal
from pathlib import Path

logger = logging.getLogger(__name__)

class BaseRepository:
    """Base repository class with common database operations."""
    
    def __init__(self, db_path: Optional[str] = None):
        if db_path is None:
            # Default to ../db/portai.db relative to this file
            current_dir = Path(__file__).parent
            self.db_path = str(current_dir.parent.parent / "db" / "portai.db")
        else:
            self.db_path = db_path
    
    @contextmanager
    def get_connection(self):
        """Get database connection with proper error handling."""
        conn = None
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON")
            yield conn
        except sqlite3.Error as e:
            logger.error(f"Database error: {e}")
            if conn:
                conn.rollback()
            raise
        finally:
            if conn:
                conn.close()
    
    @contextmanager
    def get_transaction(self):
        """Get database connection with transaction support."""
        conn = None
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON")
            yield conn
        except sqlite3.Error as e:
            logger.error(f"Transaction error: {e}")
            if conn:
                conn.rollback()
            raise
        finally:
            if conn:
                conn.close()
    
    def execute_query(self, query: str, params: tuple = (), fetch: str = "all") -> Optional[List[Dict[str, Any]]]:
        """Execute a query and return results."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            
            if fetch == "all":
                rows = cursor.fetchall()
                return [dict(row) for row in rows] if rows else []
            elif fetch == "one":
                row = cursor.fetchone()
                return dict(row) if row else None
            elif fetch == "none":
                conn.commit()
                return cursor.lastrowid
    
    def execute_transaction(self, queries: List[tuple]) -> Optional[int]:
        """Execute multiple queries in a transaction."""
        with self.get_transaction() as conn:
            cursor = conn.cursor()
            try:
                for query, params in queries:
                    cursor.execute(query, params)
                conn.commit()
                return cursor.lastrowid
            except sqlite3.Error as e:
                conn.rollback()
                logger.error(f"Transaction failed: {e}")
                raise
