# init_data.py - Database initialization with test data
"""
Initialize database with test users and mock portfolios.
This script creates test users with realistic portfolio data for development and testing.
"""

import sqlite3
import logging
from datetime import datetime, timezone, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Dict, List, Any

logger = logging.getLogger(__name__)

class DatabaseInitializer:
    """Handles database initialization with test data."""
    
    def __init__(self, db_path: str = None):
        if db_path is None:
            # Default to ../db/portai.db relative to this file
            current_dir = Path(__file__).parent
            self.db_path = str(current_dir.parent.parent / "db" / "portai.db")
        else:
            self.db_path = db_path
    
    def get_connection(self) -> sqlite3.Connection:
        """Get database connection."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn
    
    def user_exists(self, user_id: str) -> bool:
        """Check if user exists in database."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT 1 FROM users WHERE user_id = ?", (user_id,))
            return cursor.fetchone() is not None
    
    def create_test_users(self):
        """Create test users with realistic data."""
        test_users = [
            {
                "user_id": "test_user",
                "email": "test@example.com",
                "name": "Test User",
                "equity": 100000.0,
                "risk_tolerance": "MODERATE",
                "created_at": datetime.now(timezone.utc) - timedelta(days=30),
                "updated_at": datetime.now(timezone.utc)
            },
            {
                "user_id": "john_doe",
                "email": "john.doe@example.com", 
                "name": "John Doe",
                "equity": 250000.0,
                "risk_tolerance": "HIGH",
                "created_at": datetime.now(timezone.utc) - timedelta(days=60),
                "updated_at": datetime.now(timezone.utc)
            }
        ]
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            for user in test_users:
                if not self.user_exists(user["user_id"]):
                    cursor.execute("""
                        INSERT INTO users (user_id, email, name, equity, risk_tolerance, created_at, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (
                        user["user_id"],
                        user["email"],
                        user["name"],
                        user["equity"],
                        user["risk_tolerance"],
                        user["created_at"].isoformat(),
                        user["updated_at"].isoformat()
                    ))
                    logger.info(f"Created test user: {user['name']} ({user['user_id']})")
                else:
                    logger.info(f"Test user already exists: {user['user_id']}")
            
            conn.commit()
    
    def create_mock_portfolios(self):
        """Create mock portfolio positions for test users."""
        
        # Mock portfolio data
        portfolios = {
            "test_user": [
                {
                    "ticker": "AAPL",
                    "shares_owned": 50,
                    "average_cost_basis": 150.0,
                    "total_cost": 7500.0,
                    "current_value": 7750.0,
                    "unrealized_pnl": 250.0,
                    "unrealized_pnl_percent": 3.33,
                    "last_updated": datetime.now(timezone.utc),
                    "created_at": datetime.now(timezone.utc) - timedelta(days=25)
                },
                {
                    "ticker": "MSFT", 
                    "shares_owned": 30,
                    "average_cost_basis": 300.0,
                    "total_cost": 9000.0,
                    "current_value": 9300.0,
                    "unrealized_pnl": 300.0,
                    "unrealized_pnl_percent": 3.33,
                    "last_updated": datetime.now(timezone.utc),
                    "created_at": datetime.now(timezone.utc) - timedelta(days=20)
                },
                {
                    "ticker": "GOOGL",
                    "shares_owned": 20,
                    "average_cost_basis": 2500.0,
                    "total_cost": 50000.0,
                    "current_value": 49000.0,
                    "unrealized_pnl": -1000.0,
                    "unrealized_pnl_percent": -2.0,
                    "last_updated": datetime.now(timezone.utc),
                    "created_at": datetime.now(timezone.utc) - timedelta(days=15)
                }
            ],
            "john_doe": [
                {
                    "ticker": "TSLA",
                    "shares_owned": 100,
                    "average_cost_basis": 200.0,
                    "total_cost": 20000.0,
                    "current_value": 22000.0,
                    "unrealized_pnl": 2000.0,
                    "unrealized_pnl_percent": 10.0,
                    "last_updated": datetime.now(timezone.utc),
                    "created_at": datetime.now(timezone.utc) - timedelta(days=45)
                },
                {
                    "ticker": "NVDA",
                    "shares_owned": 80,
                    "average_cost_basis": 400.0,
                    "total_cost": 32000.0,
                    "current_value": 36000.0,
                    "unrealized_pnl": 4000.0,
                    "unrealized_pnl_percent": 12.5,
                    "last_updated": datetime.now(timezone.utc),
                    "created_at": datetime.now(timezone.utc) - timedelta(days=40)
                },
                {
                    "ticker": "META",
                    "shares_owned": 60,
                    "average_cost_basis": 300.0,
                    "total_cost": 18000.0,
                    "current_value": 16800.0,
                    "unrealized_pnl": -1200.0,
                    "unrealized_pnl_percent": -6.67,
                    "last_updated": datetime.now(timezone.utc),
                    "created_at": datetime.now(timezone.utc) - timedelta(days=35)
                },
                {
                    "ticker": "AMZN",
                    "shares_owned": 40,
                    "average_cost_basis": 120.0,
                    "total_cost": 4800.0,
                    "current_value": 5200.0,
                    "unrealized_pnl": 400.0,
                    "unrealized_pnl_percent": 8.33,
                    "last_updated": datetime.now(timezone.utc),
                    "created_at": datetime.now(timezone.utc) - timedelta(days=30)
                }
            ]
        }
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            for user_id, positions in portfolios.items():
                # Clear existing positions for this user
                cursor.execute("DELETE FROM portfolio_positions WHERE user_id = ?", (user_id,))
                
                for position in positions:
                    cursor.execute("""
                        INSERT INTO portfolio_positions 
                        (user_id, ticker, shares_owned, average_cost_basis, total_cost, current_value, unrealized_pnl, unrealized_pnl_percent, last_updated, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        user_id,
                        position["ticker"],
                        position["shares_owned"],
                        position["average_cost_basis"],
                        position["total_cost"],
                        position["current_value"],
                        position["unrealized_pnl"],
                        position["unrealized_pnl_percent"],
                        position["last_updated"].isoformat(),
                        position["created_at"].isoformat()
                    ))
                
                logger.info(f"Created mock portfolio for {user_id}: {len(positions)} positions")
            
            conn.commit()
    
    def create_mock_transactions(self):
        """Create mock transaction history for test users."""
        
        # Mock transaction data
        transactions = {
            "test_user": [
                {
                    "ticker": "AAPL",
                    "transaction_type": "BUY",
                    "shares": 50,
                    "price_per_share": 150.0,
                    "total_amount": 7500.0,
                    "fees": 7.50,
                    "transaction_date": datetime.now(timezone.utc) - timedelta(days=25),
                    "notes": "Initial purchase"
                },
                {
                    "ticker": "MSFT",
                    "transaction_type": "BUY", 
                    "shares": 30,
                    "price_per_share": 300.0,
                    "total_amount": 9000.0,
                    "fees": 9.00,
                    "transaction_date": datetime.now(timezone.utc) - timedelta(days=20),
                    "notes": "Tech sector diversification"
                },
                {
                    "ticker": "GOOGL",
                    "transaction_type": "BUY",
                    "shares": 20,
                    "price_per_share": 2500.0,
                    "total_amount": 50000.0,
                    "fees": 50.00,
                    "transaction_date": datetime.now(timezone.utc) - timedelta(days=15),
                    "notes": "High-growth play"
                }
            ],
            "john_doe": [
                {
                    "ticker": "TSLA",
                    "transaction_type": "BUY",
                    "shares": 100,
                    "price_per_share": 200.0,
                    "total_amount": 20000.0,
                    "fees": 20.00,
                    "transaction_date": datetime.now(timezone.utc) - timedelta(days=45),
                    "notes": "EV sector bet"
                },
                {
                    "ticker": "NVDA",
                    "transaction_type": "BUY",
                    "shares": 80,
                    "price_per_share": 400.0,
                    "total_amount": 32000.0,
                    "fees": 32.00,
                    "transaction_date": datetime.now(timezone.utc) - timedelta(days=40),
                    "notes": "AI/ML exposure"
                },
                {
                    "ticker": "META",
                    "transaction_type": "BUY",
                    "shares": 60,
                    "price_per_share": 300.0,
                    "total_amount": 18000.0,
                    "fees": 18.00,
                    "transaction_date": datetime.now(timezone.utc) - timedelta(days=35),
                    "notes": "Social media play"
                },
                {
                    "ticker": "AMZN",
                    "transaction_type": "BUY",
                    "shares": 40,
                    "price_per_share": 120.0,
                    "total_amount": 4800.0,
                    "fees": 4.80,
                    "transaction_date": datetime.now(timezone.utc) - timedelta(days=30),
                    "notes": "E-commerce exposure"
                }
            ]
        }
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            for user_id, txns in transactions.items():
                # Clear existing transactions for this user
                cursor.execute("DELETE FROM portfolio_tx WHERE user_id = ?", (user_id,))
                
                for txn in txns:
                    cursor.execute("""
                        INSERT INTO portfolio_tx
                        (user_id, ticker, transaction_type, shares, price_per_share, 
                         total_amount, fees, transaction_date, notes, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        user_id,
                        txn["ticker"],
                        txn["transaction_type"],
                        txn["shares"],
                        txn["price_per_share"],
                        txn["total_amount"],
                        txn["fees"],
                        txn["transaction_date"].isoformat(),
                        txn["notes"],
                        txn["transaction_date"].isoformat()
                    ))
                
                logger.info(f"Created mock transactions for {user_id}: {len(txns)} transactions")
            
            conn.commit()
    
    def create_mock_watchlists(self):
        """Create mock watchlist data for test users."""
        
        # Mock watchlist data
        watchlists = {
            "test_user": [
                "NVDA",  # NVIDIA - AI/ML chip leader
                "TSLA",  # Tesla - EV leader
                "AMZN",  # Amazon - E-commerce giant
                "META",  # Meta - Social media
                "NFLX",  # Netflix - Streaming
                "AMD"    # AMD - Semiconductor competitor
            ],
            "john_doe": [
                "AAPL",  # Apple - Tech giant
                "GOOGL", # Google - Search/cloud
                "MSFT"   # Microsoft - Enterprise software
            ]
        }
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            for user_id, tickers in watchlists.items():
                # Clear existing watchlist for this user
                cursor.execute("DELETE FROM user_watchlist WHERE user_id = ?", (user_id,))
                
                for ticker in tickers:
                    cursor.execute("""
                        INSERT INTO user_watchlist (user_id, ticker, added_at)
                        VALUES (?, ?, ?)
                    """, (
                        user_id,
                        ticker,
                        datetime.now(timezone.utc) - timedelta(days=10)
                    ))
                
                logger.info(f"Created mock watchlist for {user_id}: {len(tickers)} stocks")
            
            conn.commit()
    
    def initialize_all(self):
        """Initialize all test data."""
        try:
            logger.info("Starting database initialization with test data...")
            
            # Create test users
            self.create_test_users()
            
            # Create mock portfolios
            self.create_mock_portfolios()
            
            # Create mock transactions
            self.create_mock_transactions()
            
            # Create mock watchlists
            self.create_mock_watchlists()
            
            logger.info("Database initialization completed successfully")
            return True
            
        except Exception as e:
            logger.error(f"Database initialization failed: {e}")
            return False

def initialize_test_data(db_path: str = None):
    """Initialize database with test data."""
    initializer = DatabaseInitializer(db_path)
    return initializer.initialize_all()

if __name__ == "__main__":
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Initialize test data
    success = initialize_test_data()
    exit(0 if success else 1)
