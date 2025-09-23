# PortAI Database Schema

## Overview
The PortAI database uses SQLite to store financial data, user interactions, portfolio information, and ML predictions. The schema is designed to support the financial advisor chatbot's core functionality.

## Database Tables

### Core Financial Data Tables

#### `historical_prices`
Stores historical stock price data for ML training and analysis.
- **Primary Key**: `id` (auto-increment)
- **Unique Constraint**: `(ticker, date)` - prevents duplicate data for same stock/date
- **Key Fields**:
  - `ticker`: Stock symbol (e.g., AAPL, TSLA)
  - `date`: Trading date
  - `open_price`, `high_price`, `low_price`, `close_price`: OHLC data
  - `adjusted_close`: Split/dividend adjusted close price
  - `volume`: Trading volume
- **Indexes**: `(ticker, date)`, `(date)` for query performance

#### `market_cache`
Real-time market data cache for current stock prices and metrics.
- **Primary Key**: `id` (auto-increment)
- **Unique Constraint**: `ticker` - one record per stock
- **Key Fields**:
  - `current_price`: Latest stock price
  - `change_amount`, `change_percent`: Price change from previous close
  - `volume`: Current trading volume
  - `market_cap`: Market capitalization
  - `high_52_week`, `low_52_week`: 52-week price range
  - `pe_ratio`: Price-to-earnings ratio
  - `dividend_yield`: Dividend yield percentage
- **Indexes**: `(ticker)`, `(last_updated)` for quick lookups

### User Interaction Tables

#### `user_logs`
Tracks all user interactions with the API for analytics and debugging.
- **Primary Key**: `id` (auto-increment)
- **Key Fields**:
  - `user_id`: Optional user identifier
  - `session_id`: Session tracking
  - `endpoint`: API endpoint called
  - `request_data`, `response_data`: JSON strings of request/response
  - `intent_classified`: Detected user intent
  - `ticker_mentioned`: Stock ticker if mentioned
  - `processing_time_ms`: API response time
  - `status_code`: HTTP response status
  - `error_message`: Error details if any
- **Indexes**: Multiple indexes for analytics queries

### Portfolio Management Tables

#### `portfolio_positions`
Current portfolio holdings for each user.
- **Primary Key**: `id` (auto-increment)
- **Unique Constraint**: `(user_id, ticker)` - one position per user/stock
- **Key Fields**:
  - `shares_owned`: Number of shares held
  - `average_cost_basis`: Average purchase price
  - `total_cost`: Total amount invested
  - `current_value`: Current market value
  - `unrealized_pnl`: Unrealized profit/loss
  - `unrealized_pnl_percent`: P&L as percentage
- **Indexes**: `(user_id)`, `(ticker)`, `(last_updated)`

#### `portfolio_tx`
Transaction history for portfolio tracking.
- **Primary Key**: `id` (auto-increment)
- **Key Fields**:
  - `transaction_type`: BUY, SELL, DIVIDEND, or SPLIT
  - `shares`: Number of shares in transaction
  - `price_per_share`: Transaction price
  - `total_amount`: Total transaction value
  - `fees`: Transaction fees
  - `transaction_date`: When transaction occurred
- **Indexes**: Multiple indexes for transaction history queries

### Supporting Tables

#### `stock_symbols`
Reference data for stock symbols and company information.
- **Primary Key**: `id` (auto-increment)
- **Unique Constraint**: `ticker`
- **Key Fields**:
  - `company_name`: Full company name
  - `sector`, `industry`: Business classification
  - `exchange`: Stock exchange (NASDAQ, NYSE, etc.)
  - `is_active`: Whether symbol is currently active
- **Sample Data**: Pre-populated with major stocks

#### `ml_predictions`
Cache for ML model predictions to avoid recalculation.
- **Primary Key**: `id` (auto-increment)
- **Unique Constraint**: `(ticker, prediction_date, horizon_days)`
- **Key Fields**:
  - `predicted_price`: ML model prediction
  - `confidence_score`: Model confidence (0.0-1.0)
  - `model_version`: ML model version used
  - `features_used`: JSON string of features used

#### `news_cache`
Financial news articles cache for the news API.
- **Primary Key**: `id` (auto-increment)
- **Unique Constraint**: `news_id`
- **Key Fields**:
  - `title`, `summary`: News content
  - `source`: News source (e.g., Bloomberg, Reuters)
  - `published_at`: Publication timestamp
  - `category`: News category (market, crypto, earnings, economy)
  - `content_hash`: For deduplication

## Database Views

### `portfolio_summary`
Joins portfolio positions with company information for easy portfolio overview.

### `recent_predictions`
Shows recent ML predictions for quick access.

### `market_performance`
Combines market cache with company info for performance analysis.

## Schema Relationships

```mermaid
erDiagram
    stock_symbols ||--o{ historical_prices : "ticker"
    stock_symbols ||--o{ market_cache : "ticker"
    stock_symbols ||--o{ portfolio_positions : "ticker"
    stock_symbols ||--o{ portfolio_tx : "ticker"
    stock_symbols ||--o{ ml_predictions : "ticker"
    
    portfolio_positions ||--o{ portfolio_tx : "user_id, ticker"
    
    user_logs ||--o{ stock_symbols : "ticker_mentioned"
```

## Database Initialization

### Quick Start
```bash
# Create database with schema
python db/init.py

# Verify database structure
python db/init.py verify
```

### Migration System
```bash
# Create new migration
python db/migrate.py create "Add new column to table"

# Apply pending migrations
python db/migrate.py apply
```

## Performance Considerations

- **Indexes**: Strategic indexes on frequently queried columns
- **Composite Keys**: Unique constraints prevent data duplication
- **Views**: Pre-joined data for common queries
- **Caching**: Market data and predictions cached to reduce API calls

## Future Enhancements

- **Alembic Integration**: Professional migration system
- **Partitioning**: Historical data partitioning by date
- **Compression**: Data compression for historical prices
- **Replication**: Read replicas for analytics queries

## Data Integrity

- **Foreign Key Constraints**: Ensures referential integrity
- **Check Constraints**: Validates data ranges and formats
- **Unique Constraints**: Prevents duplicate records
- **Default Values**: Sensible defaults for optional fields

## Security Notes

- **User Data**: User IDs are text fields for flexibility
- **Sensitive Data**: No financial account numbers or SSNs stored
- **Audit Trail**: All changes tracked with timestamps
- **Input Validation**: API layer validates all inputs before storage
