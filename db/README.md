# Database

SQLite schema and migrations (TASK-004). Comprehensive database structure for financial data, user interactions, and portfolio management.

## Files
- `schema.sql` - Complete database schema with all tables, indexes, and views
- `init.py` - Database initialization script
- `migrate.py` - Simple migration system for schema changes
- `migrations/` - Directory for migration files

## Quick Start
```bash
# Create database with schema
python db/init.py

# Verify database structure
python db/init.py verify

# Create new migration
python db/migrate.py create "Description of changes"

# Apply pending migrations
python db/migrate.py apply
```

## Schema Overview
- **Core Tables**: historical_prices, market_cache, user_logs
- **Portfolio**: portfolio_positions, portfolio_tx
- **Supporting**: stock_symbols, ml_predictions, news_cache
- **Views**: portfolio_summary, recent_predictions, market_performance

See `docs/database-schema.md` for complete documentation.

