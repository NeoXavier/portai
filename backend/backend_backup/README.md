# Backend

FastAPI backend for the PortAI Financial Advisor Chatbot with modular architecture.

## Architecture

The backend follows a clean, modular structure:

```
backend/
├── app/                    # FastAPI application
│   ├── main.py            # FastAPI entrypoint
│   └── api/v1/            # API version 1 routes
│       ├── routes_recommend.py  # Recommendation endpoints
│       └── routes_shortlist.py  # Shortlist endpoints
├── core/                  # Core functionality
│   ├── config.py          # Configuration management
│   └── logging.py         # Structured logging
├── data/                  # Data layer
│   ├── fetch.py           # Data fetching (yfinance)
│   ├── cache.py           # Caching layer
│   └── universe.py        # Ticker universe management
├── strategy/              # Trading strategy engine
│   ├── params.py          # Strategy parameters
│   ├── indicators.py      # Technical indicators
│   ├── rules.py           # Trading rules
│   ├── features.py        # Feature engineering
│   ├── meta.py            # Meta-learning (XGBoost)
│   ├── engine.py          # Backtesting engine
│   ├── inference.py       # Strategy inference
│   └── types.py           # Strategy data types
├── services/              # Business logic services
│   └── recommender_service.py  # Recommendation orchestration
├── models/                # Data models
│   ├── requests.py        # Request models
│   └── responses.py       # Response models
├── storage/               # Model storage
│   ├── models/            # Saved ML models
│   └── thresholds/        # Model thresholds
├── scripts/               # Utility scripts
│   ├── train_meta.py      # Training pipeline
│   └── backtest_cli.py    # CLI backtesting
└── tests/                 # Test suite
```

## Features

- **Modular Architecture**: Clean separation of concerns
- **FastAPI Framework**: Automatic OpenAPI documentation
- **Strategy Engine**: Complete trading strategy implementation
- **Meta-Learning**: XGBoost-based meta-model for signal filtering
- **Data Pipeline**: Integrated data fetching and caching
- **Backtesting**: Historical strategy performance testing
- **Real-time Inference**: Live trading signal generation

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Run the development server
python -m app.main
```

## API Endpoints

### Recommendation API (`/api/v1/`)
- `POST /classify` - Intent classification
- `POST /predict` - Stock prediction
- `POST /chat` - Chat with AI
- `GET /news` - Financial news
- `GET /price/{ticker}` - Stock price

### Shortlist API (`/api/v1/`)
- `GET /shortlist` - Get recommended stock shortlist

### System
- `GET /healthz` - Health check
- `GET /api/v1/` - API root

## Development

### Documentation
- Swagger UI: `http://localhost:8000/api/v1/docs`
- ReDoc: `http://localhost:8000/api/v1/redoc`
- OpenAPI JSON: `http://localhost:8000/api/v1/openapi.json`

### Testing
```bash
# Run tests
python -m pytest tests/

# Run specific test
python -m pytest tests/test_strategy.py
```

### Training
```bash
# Train meta-model
python scripts/train_meta.py

# Run backtest
python scripts/backtest_cli.py --ticker AAPL --start 2023-01-01
```

## Configuration

Set environment variables for configuration:
- `ACCEPT_PCT` - Acceptance percentage for signals
- `MAX_POSITIONS` - Maximum portfolio positions
- `RSI_OS` - RSI oversold threshold
- `MOM_RANGE` - Momentum range parameters

## Status

- ✅ **Completed**: Basic FastAPI setup, API endpoints, data models
- 🚧 **In Progress**: Strategy implementation, meta-learning
- 📋 **Planned**: Backtesting engine, real-time inference