# Database Schema Documentation

This document describes the database schema, tables, relationships, and key indexes for the PortAI system.

## Database Overview

**Database Type**: SQLite 3  
**Database File**: `backend/db/portai.db`  
**Schema Version**: 1.0.0  
**Migration Strategy**: Direct schema initialization

## Table Structure

### 1. Users Table

**Purpose**: Stores user profiles and preferences for personalized recommendations.

```sql
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL UNIQUE,
    email TEXT NOT NULL,
    name TEXT NOT NULL,
    equity DECIMAL(12,2) NOT NULL DEFAULT 100000.0,
    risk_tolerance TEXT NOT NULL DEFAULT 'MODERATE',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

**Fields**:
- `id` - Auto-incrementing primary key
- `user_id` - Unique user identifier (string)
- `email` - User email address
- `name` - User display name
- `equity` - Initial/current cash balance (default: $100,000)
- `risk_tolerance` - Risk preference (LOW, MODERATE, HIGH)
- `created_at` - Account creation timestamp
- `updated_at` - Last profile update timestamp

**Constraints**:
- `user_id` must be unique
- `email` is required
- `equity` cannot be negative

**Indexes**:
- Primary key on `id`
- Unique index on `user_id`

**Sample Data**:
```sql
INSERT INTO users (user_id, email, name, equity, risk_tolerance) VALUES
('user_123', 'john@example.com', 'John Doe', 25000.00, 'MODERATE');
```

### 2. Historical Prices Table

**Purpose**: Stores historical stock price data for ML model training and analysis.

```sql
CREATE TABLE historical_prices (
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
);
```

**Fields**:
- `id` - Auto-incrementing primary key
- `ticker` - Stock symbol (e.g., AAPL, MSFT)
- `date` - Trading date
- `open` - Opening price
- `high` - Highest price of the day
- `low` - Lowest price of the day
- `close` - Closing price
- `volume` - Trading volume
- `adjusted_close` - Split/dividend adjusted closing price
- `dividend_amount` - Dividend amount per share
- `split_coefficient` - Stock split ratio

**Constraints**:
- Unique constraint on `(ticker, date)`
- All price fields must be positive
- Volume must be non-negative

**Indexes**:
- Primary key on `id`
- Composite index on `(ticker, date)`
- Index on `date` for time-series queries

**Sample Data**:
```sql
INSERT INTO historical_prices (ticker, date, open, high, low, close, volume) VALUES
('AAPL', '2024-12-19', 175.50, 176.20, 174.80, 175.25, 45234567);
```

### 3. Market Cache Table

**Purpose**: Caches current market data for quick access and reduces external API calls.

```sql
CREATE TABLE market_cache (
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
);
```

**Fields**:
- `id` - Auto-incrementing primary key
- `ticker` - Stock symbol
- `current_price` - Latest trading price
- `change_amount` - Price change in dollars
- `change_percent` - Price change percentage
- `volume` - Current day trading volume
- `market_cap` - Market capitalization
- `high_52_week` - 52-week high price
- `low_52_week` - 52-week low price
- `pe_ratio` - Price-to-earnings ratio
- `dividend_yield` - Annual dividend yield percentage

**Constraints**:
- Unique constraint on `ticker`
- Price fields must be positive

**Indexes**:
- Primary key on `id`
- Unique index on `ticker`
- Index on `last_updated` for cache expiration

### 4. Portfolio Positions Table

**Purpose**: Tracks user portfolio holdings and current positions.

```sql
CREATE TABLE portfolio_positions (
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
);
```

**Fields**:
- `id` - Auto-incrementing primary key
- `user_id` - Reference to users.user_id
- `ticker` - Stock symbol
- `shares_owned` - Number of shares held
- `average_cost_basis` - Average purchase price per share
- `total_cost` - Total amount invested in this position
- `current_value` - Current market value of position
- `unrealized_pnl` - Unrealized profit/loss in dollars
- `unrealized_pnl_percent` - Unrealized profit/loss percentage
- `last_updated` - Last position update timestamp
- `created_at` - Position creation timestamp

**Constraints**:
- Unique constraint on `(user_id, ticker)`
- `shares_owned` must be non-negative
- Cost basis must be positive

**Indexes**:
- Primary key on `id`
- Composite index on `(user_id, ticker)`
- Index on `user_id` for user portfolio queries
- Index on `ticker` for stock-specific queries

### 5. Portfolio Transactions Table

**Purpose**: Records all buy/sell transactions for audit trail and portfolio tracking.

```sql
CREATE TABLE portfolio_tx (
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
);
```

**Fields**:
- `id` - Auto-incrementing primary key
- `user_id` - Reference to users.user_id
- `ticker` - Stock symbol
- `transaction_type` - Either 'BUY' or 'SELL'
- `shares` - Number of shares transacted
- `price_per_share` - Execution price per share
- `total_amount` - Total transaction value (shares × price + fees)
- `fees` - Transaction fees
- `transaction_date` - When the transaction occurred
- `notes` - Optional transaction notes
- `created_at` - Record creation timestamp

**Constraints**:
- `transaction_type` must be 'BUY' or 'SELL'
- `shares` must be positive
- `price_per_share` must be positive
- `total_amount` must be positive

**Indexes**:
- Primary key on `id`
- Index on `user_id` for user transaction history
- Index on `ticker` for stock transaction history
- Index on `transaction_type` for buy/sell analysis
- Index on `transaction_date` for time-based queries

### 6. Stock Symbols Table

**Purpose**: Master list of stock symbols with company information.

```sql
CREATE TABLE stock_symbols (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker TEXT NOT NULL UNIQUE,
    company_name TEXT NOT NULL,
    sector TEXT,
    industry TEXT,
    exchange TEXT,
    is_active BOOLEAN DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

**Fields**:
- `id` - Auto-incrementing primary key
- `ticker` - Stock symbol
- `company_name` - Full company name
- `sector` - Business sector (e.g., Technology, Healthcare)
- `industry` - Specific industry classification
- `exchange` - Trading exchange (NASDAQ, NYSE, etc.)
- `is_active` - Whether the symbol is currently active

**Constraints**:
- `ticker` must be unique
- `company_name` is required

**Indexes**:
- Primary key on `id`
- Unique index on `ticker`
- Index on `sector` for sector-based queries
- Index on `exchange` for exchange-based queries

### 7. ML Predictions Table

**Purpose**: Stores ML model predictions for backtesting and analysis.

```sql
CREATE TABLE ml_predictions (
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
);
```

**Fields**:
- `id` - Auto-incrementing primary key
- `ticker` - Stock symbol
- `prediction_date` - Date when prediction was made
- `horizon_days` - Prediction horizon in days (1, 7, 30, etc.)
- `predicted_price` - Predicted price for the horizon
- `confidence_score` - Model confidence (0.0 to 1.0)
- `model_version` - Version of the ML model used
- `features_used` - JSON string of features used in prediction

**Constraints**:
- Unique constraint on `(ticker, prediction_date, horizon_days)`
- `confidence_score` must be between 0.0 and 1.0
- `predicted_price` must be positive

**Indexes**:
- Primary key on `id`
- Composite index on `(ticker, prediction_date, horizon_days)`
- Index on `ticker` for stock-specific predictions
- Index on `prediction_date` for time-based analysis

### 8. News Cache Table

**Purpose**: Caches financial news articles to reduce external API calls.

```sql
CREATE TABLE news_cache (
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
);
```

**Fields**:
- `id` - Auto-incrementing primary key
- `news_id` - Unique identifier from news source
- `title` - News article title
- `summary` - Article summary/description
- `source` - News source (e.g., Reuters, Bloomberg)
- `published_at` - When the article was published
- `category` - News category (e.g., earnings, market, politics)
- `url` - Link to full article
- `content_hash` - Hash for duplicate detection

**Constraints**:
- `news_id` must be unique
- `title` is required
- `source` is required

**Indexes**:
- Primary key on `id`
- Unique index on `news_id`
- Index on `published_at` for time-based queries
- Index on `category` for category filtering
- Index on `source` for source filtering

### 9. User Logs Table

**Purpose**: Comprehensive logging of user interactions and system events.

```sql
CREATE TABLE user_logs (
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
);
```

**Fields**:
- `id` - Auto-incrementing primary key
- `user_id` - User identifier (nullable for anonymous requests)
- `session_id` - Session identifier
- `endpoint` - API endpoint called
- `request_data` - JSON string of request payload
- `response_data` - JSON string of response payload
- `response_time_ms` - Request processing time in milliseconds
- `status_code` - HTTP response status code
- `intent_classified` - Intent classification result
- `ticker_mentioned` - Stock ticker mentioned in request
- `ip_address` - Client IP address
- `user_agent` - Client user agent string

**Indexes**:
- Primary key on `id`
- Index on `user_id` for user-specific logs
- Index on `session_id` for session tracking
- Index on `endpoint` for endpoint analysis
- Index on `intent_classified` for intent analysis
- Index on `ticker_mentioned` for stock-specific queries
- Index on `created_at` for time-based queries

## Key Indexes and Performance

### Composite Indexes
- `historical_prices(ticker, date)` - Fast time-series queries
- `portfolio_positions(user_id, ticker)` - Quick position lookups
- `portfolio_tx(user_id, ticker)` - User transaction history
- `ml_predictions(ticker, prediction_date, horizon_days)` - Prediction lookups

### Single-Column Indexes
- `market_cache(ticker)` - Current price lookups
- `user_logs(created_at)` - Time-based log queries
- `stock_symbols(sector)` - Sector-based filtering
- `news_cache(published_at)` - Recent news queries

### Query Performance Considerations
- **Time-series queries**: Use date indexes for historical data
- **User-specific queries**: Always include `user_id` in WHERE clauses
- **Portfolio calculations**: Use position and transaction indexes
- **Market data**: Cache frequently accessed data in `market_cache`

## Data Relationships

### Entity Relationship Diagram
```
users (1) ──── (N) portfolio_positions
users (1) ──── (N) portfolio_tx
users (1) ──── (N) user_logs

stock_symbols (1) ──── (N) historical_prices
stock_symbols (1) ──── (N) market_cache
stock_symbols (1) ──── (N) portfolio_positions
stock_symbols (1) ──── (N) portfolio_tx
stock_symbols (1) ──── (N) ml_predictions
```

### Foreign Key Relationships
- `portfolio_positions.user_id` → `users.user_id`
- `portfolio_tx.user_id` → `users.user_id`
- `user_logs.user_id` → `users.user_id`
- All ticker fields reference `stock_symbols.ticker`

## Data Integrity and Constraints

### Check Constraints
- `portfolio_tx.transaction_type` IN ('BUY', 'SELL')
- `ml_predictions.confidence_score` BETWEEN 0.0 AND 1.0
- All price fields must be positive
- All share counts must be non-negative

### Unique Constraints
- `users.user_id` - Unique user identifiers
- `historical_prices(ticker, date)` - One price per ticker per day
- `market_cache.ticker` - One current price per ticker
- `portfolio_positions(user_id, ticker)` - One position per user per ticker
- `stock_symbols.ticker` - Unique stock symbols
- `ml_predictions(ticker, prediction_date, horizon_days)` - Unique predictions

## Data Access Patterns

### Read-Heavy Operations
- Market data queries (price lookups)
- Portfolio value calculations
- News article retrieval
- User interaction logs

### Write-Heavy Operations
- Transaction recording
- Market data updates
- User log entries
- ML prediction storage

### Batch Operations
- Historical data loading
- Market data cache updates
- News cache refreshes
- ML prediction generation

## Backup and Recovery

### Backup Strategy
- **Daily backups**: Full database dump
- **Transaction logs**: SQLite WAL files
- **Point-in-time recovery**: Using SQLite backup API

### Recovery Procedures
1. Stop application services
2. Restore database file from backup
3. Rebuild indexes if necessary
4. Verify data integrity
5. Restart services

## Migration and Schema Evolution

### Schema Versioning
- Version numbers in schema comments
- Migration scripts for schema changes
- Backward compatibility considerations

### Future Schema Changes
- Add new tables for advanced features
- Extend existing tables with new columns
- Add new indexes for performance optimization
- Implement database partitioning for large datasets
