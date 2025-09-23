# Data Fetchers

Modules to fetch market prices (yfinance) and financial news with comprehensive caching and data normalization.

## Features

- **Price Fetcher**: Stock prices from yfinance with splits/dividends adjustment
- **News Fetcher**: Financial news from NewsAPI and Alpha Vantage with fallback to mock data
- **Data Caching**: Automatic caching to database with TTL management
- **Gap Handling**: Fills missing data points and handles holidays
- **Timezone Normalization**: All timestamps converted to UTC
- **Error Handling**: Robust error handling with fallback mechanisms

## Files

- `price_fetcher.py` - Stock price fetching using yfinance
- `news_fetcher.py` - Financial news fetching from multiple sources
- `requirements.txt` - Python dependencies
- `test_data_fetchers.py` - Comprehensive unit tests
- `demo.py` - Demonstration script

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Run tests
python test_data_fetchers.py

# Run demo
python demo.py
```

## Usage Examples

### Price Fetcher
```python
from data_fetchers import PriceFetcher

fetcher = PriceFetcher()

# Get current price
current = fetcher.get_current_price('AAPL')

# Get historical data
historical = fetcher.get_prices('AAPL', start_date, end_date)

# Get recent prices (last 90 days)
recent = fetcher.get_recent_prices('AAPL', days=90)
```

### News Fetcher
```python
from data_fetchers import NewsFetcher

fetcher = NewsFetcher()

# Get general news
news = fetcher.get_news(limit=10)

# Get specific news
fed_news = fetcher.get_news(query='federal reserve', limit=5)

# Get cached news
cached = fetcher.get_cached_news(limit=10)
```

## Configuration

Set environment variables for API access:
- `NEWS_API_KEY` - NewsAPI.org API key
- `ALPHA_VANTAGE_KEY` - Alpha Vantage API key

Without API keys, the system falls back to mock data for testing.

## Data Normalization

- **Timestamps**: All converted to UTC timezone
- **Gaps**: Missing data filled using forward/backward fill
- **Holidays**: Business day calendar used for date ranges
- **Splits/Dividends**: Automatically adjusted in historical data
- **Deduplication**: News articles deduplicated using content hashing

