-- PortAI Database Schema
-- Financial Advisor Chatbot Database

-- Enable foreign key constraints
PRAGMA foreign_keys = ON;

-- Historical stock prices table
CREATE TABLE IF NOT EXISTS historical_prices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker TEXT NOT NULL,
    date DATE NOT NULL,
    open_price DECIMAL(10,4) NOT NULL,
    high_price DECIMAL(10,4) NOT NULL,
    low_price DECIMAL(10,4) NOT NULL,
    close_price DECIMAL(10,4) NOT NULL,
    adjusted_close DECIMAL(10,4) NOT NULL,
    volume BIGINT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- Composite unique constraint
    UNIQUE(ticker, date),
    
);

-- Market cache for real-time data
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
    
    -- Unique constraint per ticker
    UNIQUE(ticker),
    
);

-- User interaction logs
CREATE TABLE IF NOT EXISTS user_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT,
    session_id TEXT NOT NULL,
    endpoint TEXT NOT NULL,
    request_data TEXT, -- JSON string of request
    response_data TEXT, -- JSON string of response
    intent_classified TEXT,
    ticker_mentioned TEXT,
    processing_time_ms INTEGER,
    status_code INTEGER NOT NULL,
    error_message TEXT,
    ip_address TEXT,
    user_agent TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- Indexes for analytics
);

-- Portfolio positions (current holdings)
CREATE TABLE IF NOT EXISTS portfolio_positions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    ticker TEXT NOT NULL,
    shares_owned DECIMAL(12,4) NOT NULL DEFAULT 0,
    average_cost_basis DECIMAL(10,4) NOT NULL,
    total_cost DECIMAL(12,2) NOT NULL,
    current_value DECIMAL(12,2),
    unrealized_pnl DECIMAL(12,2),
    unrealized_pnl_percent DECIMAL(8,4),
    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- Composite unique constraint
    UNIQUE(user_id, ticker),
    
    -- Indexes for portfolio queries
);

-- Portfolio transactions (buy/sell history)
CREATE TABLE IF NOT EXISTS portfolio_tx (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    ticker TEXT NOT NULL,
    transaction_type TEXT NOT NULL CHECK (transaction_type IN ('BUY', 'SELL', 'DIVIDEND', 'SPLIT')),
    shares DECIMAL(12,4) NOT NULL,
    price_per_share DECIMAL(10,4) NOT NULL,
    total_amount DECIMAL(12,2) NOT NULL,
    fees DECIMAL(8,2) DEFAULT 0,
    transaction_date TIMESTAMP NOT NULL,
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- Indexes for transaction history
);

-- Additional tables for enhanced functionality

-- Stock symbols and company info
CREATE TABLE IF NOT EXISTS stock_symbols (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker TEXT NOT NULL UNIQUE,
    company_name TEXT NOT NULL,
    sector TEXT,
    industry TEXT,
    exchange TEXT,
    is_active BOOLEAN DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
);

-- ML model predictions cache
CREATE TABLE IF NOT EXISTS ml_predictions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker TEXT NOT NULL,
    prediction_date DATE NOT NULL,
    horizon_days INTEGER NOT NULL,
    predicted_price DECIMAL(10,4) NOT NULL,
    confidence_score DECIMAL(3,2) NOT NULL,
    model_version TEXT,
    features_used TEXT, -- JSON string of features
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- Composite unique constraint
    UNIQUE(ticker, prediction_date, horizon_days)
);

-- News articles cache
CREATE TABLE IF NOT EXISTS news_cache (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    news_id TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    summary TEXT,
    source TEXT NOT NULL,
    published_at TIMESTAMP NOT NULL,
    category TEXT,
    url TEXT,
    content_hash TEXT, -- For deduplication
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes for performance
CREATE INDEX IF NOT EXISTS idx_historical_prices_ticker_date ON historical_prices (ticker, date);
CREATE INDEX IF NOT EXISTS idx_historical_prices_date ON historical_prices (date);

CREATE INDEX IF NOT EXISTS idx_market_cache_ticker ON market_cache (ticker);
CREATE INDEX IF NOT EXISTS idx_market_cache_updated ON market_cache (last_updated);

CREATE INDEX IF NOT EXISTS idx_user_logs_user_id ON user_logs (user_id);
CREATE INDEX IF NOT EXISTS idx_user_logs_session_id ON user_logs (session_id);
CREATE INDEX IF NOT EXISTS idx_user_logs_endpoint ON user_logs (endpoint);
CREATE INDEX IF NOT EXISTS idx_user_logs_intent ON user_logs (intent_classified);
CREATE INDEX IF NOT EXISTS idx_user_logs_ticker ON user_logs (ticker_mentioned);
CREATE INDEX IF NOT EXISTS idx_user_logs_created ON user_logs (created_at);

CREATE INDEX IF NOT EXISTS idx_portfolio_positions_user_id ON portfolio_positions (user_id);
CREATE INDEX IF NOT EXISTS idx_portfolio_positions_ticker ON portfolio_positions (ticker);
CREATE INDEX IF NOT EXISTS idx_portfolio_positions_updated ON portfolio_positions (last_updated);

CREATE INDEX IF NOT EXISTS idx_portfolio_tx_user_id ON portfolio_tx (user_id);
CREATE INDEX IF NOT EXISTS idx_portfolio_tx_ticker ON portfolio_tx (ticker);
CREATE INDEX IF NOT EXISTS idx_portfolio_tx_type ON portfolio_tx (transaction_type);
CREATE INDEX IF NOT EXISTS idx_portfolio_tx_date ON portfolio_tx (transaction_date);
CREATE INDEX IF NOT EXISTS idx_portfolio_tx_created ON portfolio_tx (created_at);

CREATE INDEX IF NOT EXISTS idx_stock_symbols_ticker ON stock_symbols (ticker);
CREATE INDEX IF NOT EXISTS idx_stock_symbols_sector ON stock_symbols (sector);
CREATE INDEX IF NOT EXISTS idx_stock_symbols_exchange ON stock_symbols (exchange);

CREATE INDEX IF NOT EXISTS idx_ml_predictions_ticker ON ml_predictions (ticker);
CREATE INDEX IF NOT EXISTS idx_ml_predictions_date ON ml_predictions (prediction_date);
CREATE INDEX IF NOT EXISTS idx_ml_predictions_horizon ON ml_predictions (horizon_days);

CREATE INDEX IF NOT EXISTS idx_news_cache_published ON news_cache (published_at);
CREATE INDEX IF NOT EXISTS idx_news_cache_category ON news_cache (category);
CREATE INDEX IF NOT EXISTS idx_news_cache_source ON news_cache (source);
CREATE INDEX IF NOT EXISTS idx_news_cache_hash ON news_cache (content_hash);

-- Insert some sample stock symbols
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
    ('JNJ', 'Johnson & Johnson', 'Healthcare', 'Drug Manufacturers - General', 'NYSE');

-- Create views for common queries

-- Portfolio summary view
CREATE VIEW IF NOT EXISTS portfolio_summary AS
SELECT 
    p.user_id,
    p.ticker,
    s.company_name,
    p.shares_owned,
    p.average_cost_basis,
    p.total_cost,
    p.current_value,
    p.unrealized_pnl,
    p.unrealized_pnl_percent,
    p.last_updated
FROM portfolio_positions p
JOIN stock_symbols s ON p.ticker = s.ticker
WHERE p.shares_owned > 0;

-- Recent predictions view
CREATE VIEW IF NOT EXISTS recent_predictions AS
SELECT 
    ticker,
    prediction_date,
    horizon_days,
    predicted_price,
    confidence_score,
    model_version,
    created_at
FROM ml_predictions
WHERE prediction_date >= date('now', '-30 days')
ORDER BY created_at DESC;

-- Market performance view
CREATE VIEW IF NOT EXISTS market_performance AS
SELECT 
    ticker,
    company_name,
    current_price,
    change_amount,
    change_percent,
    volume,
    market_cap,
    last_updated
FROM market_cache mc
JOIN stock_symbols ss ON mc.ticker = ss.ticker
ORDER BY change_percent DESC;
