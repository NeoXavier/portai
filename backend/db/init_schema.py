#!/usr/bin/env python3
"""
Database schema initialization script
Creates all required tables for the PortAI application.
"""

import sqlite3
import os
from pathlib import Path

def init_schema():
    """Initialize the database schema."""
    
    # Ensure db directory exists
    db_dir = Path("db")
    db_dir.mkdir(exist_ok=True)
    
    db_path = db_dir / "portai.db"
    
    # Connect to database
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()
    
    try:
        # Create tables one by one to avoid syntax errors
        
        # Users table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL UNIQUE,
            email TEXT NOT NULL,
            name TEXT NOT NULL,
            equity DECIMAL(12,2) NOT NULL DEFAULT 100000.0,
            risk_tolerance TEXT NOT NULL DEFAULT 'MODERATE',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)
        
        # Historical prices table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS historical_prices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticker TEXT NOT NULL,
            date DATE NOT NULL,
            open DECIMAL(10,4) NOT NULL,
            high DECIMAL(10,4) NOT NULL,
            low DECIMAL(10,4) NOT NULL,
            close DECIMAL(10,4) NOT NULL,
            volume BIGINT NOT NULL,
            adjusted_close DECIMAL(10,4),
            dividend_amount DECIMAL(8,4) DEFAULT 0,
            split_coefficient DECIMAL(8,4) DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(ticker, date)
        )
        """)
        
        # Market cache table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS market_cache (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticker TEXT NOT NULL,
            current_price DECIMAL(10,4) NOT NULL,
            change_amount DECIMAL(10,4) NOT NULL,
            change_percent DECIMAL(5,2) NOT NULL,
            volume BIGINT NOT NULL,
            market_cap BIGINT,
            high_52_week DECIMAL(10,4),
            low_52_week DECIMAL(10,4),
            pe_ratio DECIMAL(8,2),
            dividend_yield DECIMAL(5,2),
            last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(ticker)
        )
        """)
        
        # User logs table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT,
            session_id TEXT,
            endpoint TEXT,
            request_data TEXT,
            response_data TEXT,
            response_time_ms INTEGER,
            status_code INTEGER,
            intent_classified TEXT,
            ticker_mentioned TEXT,
            ip_address TEXT,
            user_agent TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)
        
        # Portfolio positions table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS portfolio_positions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            ticker TEXT NOT NULL,
            shares_owned INTEGER NOT NULL,
            average_cost_basis DECIMAL(10,4) NOT NULL,
            total_cost DECIMAL(12,4) NOT NULL,
            current_value DECIMAL(12,4),
            unrealized_pnl DECIMAL(12,4),
            unrealized_pnl_percent DECIMAL(5,2),
            last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(user_id, ticker)
        )
        """)
        
        # Portfolio transactions table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS portfolio_tx (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            ticker TEXT NOT NULL,
            transaction_type TEXT NOT NULL CHECK (transaction_type IN ('BUY', 'SELL')),
            shares INTEGER NOT NULL,
            price_per_share DECIMAL(10,4) NOT NULL,
            total_amount DECIMAL(12,4) NOT NULL,
            fees DECIMAL(8,4) DEFAULT 0,
            transaction_date TIMESTAMP NOT NULL,
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)
        
        # Stock symbols table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS stock_symbols (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticker TEXT NOT NULL UNIQUE,
            company_name TEXT NOT NULL,
            sector TEXT,
            industry TEXT,
            exchange TEXT,
            is_active BOOLEAN DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)
        
        # ML predictions table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS ml_predictions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticker TEXT NOT NULL,
            prediction_date DATE NOT NULL,
            horizon_days INTEGER NOT NULL,
            predicted_price DECIMAL(10,4) NOT NULL,
            confidence_score DECIMAL(3,2) NOT NULL,
            model_version TEXT,
            features_used TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(ticker, prediction_date, horizon_days)
        )
        """)
        
        # News cache table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS news_cache (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            news_id TEXT NOT NULL UNIQUE,
            title TEXT NOT NULL,
            summary TEXT,
            source TEXT NOT NULL,
            published_at TIMESTAMP NOT NULL,
            category TEXT,
            url TEXT,
            content_hash TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)
        
        # User watchlist table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_watchlist (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            ticker TEXT NOT NULL,
            added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(user_id, ticker)
        )
        """)
        
        # Create indexes
        indexes = [
            "CREATE INDEX IF NOT EXISTS idx_historical_prices_ticker_date ON historical_prices (ticker, date)",
            "CREATE INDEX IF NOT EXISTS idx_historical_prices_date ON historical_prices (date)",
            "CREATE INDEX IF NOT EXISTS idx_market_cache_ticker ON market_cache (ticker)",
            "CREATE INDEX IF NOT EXISTS idx_market_cache_updated ON market_cache (last_updated)",
            "CREATE INDEX IF NOT EXISTS idx_user_logs_user_id ON user_logs (user_id)",
            "CREATE INDEX IF NOT EXISTS idx_user_logs_session_id ON user_logs (session_id)",
            "CREATE INDEX IF NOT EXISTS idx_user_logs_endpoint ON user_logs (endpoint)",
            "CREATE INDEX IF NOT EXISTS idx_user_logs_intent ON user_logs (intent_classified)",
            "CREATE INDEX IF NOT EXISTS idx_user_logs_ticker ON user_logs (ticker_mentioned)",
            "CREATE INDEX IF NOT EXISTS idx_user_logs_created ON user_logs (created_at)",
            "CREATE INDEX IF NOT EXISTS idx_portfolio_positions_user_id ON portfolio_positions (user_id)",
            "CREATE INDEX IF NOT EXISTS idx_portfolio_positions_ticker ON portfolio_positions (ticker)",
            "CREATE INDEX IF NOT EXISTS idx_portfolio_positions_updated ON portfolio_positions (last_updated)",
            "CREATE INDEX IF NOT EXISTS idx_portfolio_tx_user_id ON portfolio_tx (user_id)",
            "CREATE INDEX IF NOT EXISTS idx_portfolio_tx_ticker ON portfolio_tx (ticker)",
            "CREATE INDEX IF NOT EXISTS idx_portfolio_tx_type ON portfolio_tx (transaction_type)",
            "CREATE INDEX IF NOT EXISTS idx_portfolio_tx_date ON portfolio_tx (transaction_date)",
            "CREATE INDEX IF NOT EXISTS idx_portfolio_tx_created ON portfolio_tx (created_at)",
            "CREATE INDEX IF NOT EXISTS idx_stock_symbols_ticker ON stock_symbols (ticker)",
            "CREATE INDEX IF NOT EXISTS idx_stock_symbols_sector ON stock_symbols (sector)",
            "CREATE INDEX IF NOT EXISTS idx_stock_symbols_exchange ON stock_symbols (exchange)",
            "CREATE INDEX IF NOT EXISTS idx_ml_predictions_ticker ON ml_predictions (ticker)",
            "CREATE INDEX IF NOT EXISTS idx_ml_predictions_date ON ml_predictions (prediction_date)",
            "CREATE INDEX IF NOT EXISTS idx_ml_predictions_horizon ON ml_predictions (horizon_days)",
            "CREATE INDEX IF NOT EXISTS idx_news_cache_published ON news_cache (published_at)",
            "CREATE INDEX IF NOT EXISTS idx_news_cache_category ON news_cache (category)",
            "CREATE INDEX IF NOT EXISTS idx_news_cache_source ON news_cache (source)",
            "CREATE INDEX IF NOT EXISTS idx_news_cache_hash ON news_cache (content_hash)",
            "CREATE INDEX IF NOT EXISTS idx_user_watchlist_user_id ON user_watchlist (user_id)",
            "CREATE INDEX IF NOT EXISTS idx_user_watchlist_ticker ON user_watchlist (ticker)"
        ]
        
        for index_sql in indexes:
            cursor.execute(index_sql)
        
        # Insert sample stock symbols
        cursor.execute("""
        INSERT OR IGNORE INTO stock_symbols (ticker, company_name, sector, industry, exchange) VALUES
            ('AAPL', 'Apple Inc.', 'Technology', 'Consumer Electronics', 'NASDAQ'),
            ('TSLA', 'Tesla Inc.', 'Consumer Cyclical', 'Auto Manufacturers', 'NASDAQ'),
            ('GOOGL', 'Alphabet Inc.', 'Technology', 'Internet Content & Information', 'NASDAQ'),
            ('MSFT', 'Microsoft Corporation', 'Technology', 'Software - Infrastructure', 'NASDAQ'),
            ('NVDA', 'NVIDIA Corporation', 'Technology', 'Semiconductors', 'NASDAQ'),
            ('AMZN', 'Amazon.com Inc.', 'Consumer Cyclical', 'Internet Retail', 'NASDAQ'),
            ('META', 'Meta Platforms Inc.', 'Technology', 'Internet Content & Information', 'NASDAQ'),
            ('BRK.A', 'Berkshire Hathaway Inc.', 'Financial Services', 'Insurance - Diversified', 'NYSE'),
            ('JPM', 'JPMorgan Chase & Co.', 'Financial Services', 'Banks - Diversified', 'NYSE'),
            ('JNJ', 'Johnson & Johnson', 'Healthcare', 'Drug Manufacturers - General', 'NYSE')
        """)
        
        # Commit all changes
        conn.commit()
        
        # Verify tables were created
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = cursor.fetchall()
        
        print("✅ Database schema initialized successfully!")
        print(f"📁 Database location: {db_path}")
        print(f"📊 Created {len(tables)} tables:")
        for table in tables:
            print(f"   - {table[0]}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error initializing database schema: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()

if __name__ == "__main__":
    success = init_schema()
    exit(0 if success else 1)
