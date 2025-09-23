# Backend API Routes Documentation

This document provides comprehensive documentation for all FastAPI routes in the PortAI backend system.

## API Overview

The PortAI backend provides a RESTful API built with FastAPI, organized into several router modules:

- **Main Router** (`/api/`) - API information and routing
- **Chat Router** (`/api/chat/`) - Conversational AI endpoints
- **Users Router** (`/api/users/`) - User management and portfolio operations
- **Recommend Router** (`/api/recommend/`) - ML-powered recommendations
- **Fetch Router** (`/api/fetch/`) - Data fetching from external sources
- **Health Router** (`/api/health/`) - System health and monitoring

## Base Configuration

```python
# FastAPI App Configuration
app = FastAPI(
    title="PortAI Backend",
    description="Financial Advisor Chatbot Backend API",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json"
)
```

## Route Categories

### 1. Main API Routes

| Method | Path | Purpose | Response Model | Example |
|--------|------|---------|----------------|---------|
| GET | `/` | Root redirect to API | JSONResponse | `{"location": "/api/"}` |
| GET | `/healthz` | Basic health check | HealthResponse | `{"status": "healthy", "version": "1.0.0"}` |
| GET | `/api/` | API information | Dict | API endpoints list |

#### GET `/api/`
**Purpose**: Provides API information and available endpoints

**Response Model**: `Dict[str, Any]`

**Example Response**:
```json
{
  "message": "PortAI API v1",
  "version": "1.0.0",
  "endpoints": {
    "health": "/healthz",
    "health_data": "/api/health/data",
    "health_llm": "/api/health/llm",
    "chat": "/api/chat",
    "news": "/api/fetch/news",
    "price": "/api/fetch/price/{ticker}",
    "shortlist": "/api/recommend/shortlist",
    "user_management": "/api/users/",
    "docs": "/api/docs"
  }
}
```

#### GET `/healthz`
**Purpose**: Basic health check for monitoring and deployment verification

**Response Model**: `HealthResponse`

**Example Response**:
```json
{
  "status": "healthy",
  "timestamp": "2024-12-19T15:30:00Z",
  "version": "1.0.0",
  "environment": "development"
}
```

### 2. Chat API Routes

| Method | Path | Purpose | Request Model | Response Model | Example |
|--------|------|---------|---------------|----------------|---------|
| POST | `/api/chat/` | Process chat messages | ChatRequest | ChatResponse | See below |
| POST | `/api/chat/classify` | Classify message intent | Dict | Dict | Intent classification |

#### POST `/api/chat/`
**Purpose**: Main chat endpoint for processing user messages and generating AI responses

**Request Model**: `ChatRequest`
```python
class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=1000)
    user_context: Optional[Dict[str, Any]] = None
```

**Response Model**: `ChatResponse`
```python
class ChatResponse(BaseModel):
    answer: str
    intent: IntentResult
    route_hint: str
    facts: Optional[str]
    latency_ms: int
    timestamp: datetime
```

**Example Request**:
```json
{
  "message": "Show me my portfolio performance",
  "user_context": {
    "user_id": "user123",
    "preferences": {
      "timeframe": "1M"
    }
  }
}
```

**Example Response**:
```json
{
  "answer": "Your portfolio has gained 5.2% over the past month. Your top performers are AAPL (+8.1%) and MSFT (+6.3%). I recommend considering some profit-taking on AAPL given the recent run-up.",
  "intent": {
    "category": "USER_PORTFOLIO",
    "user_id": "user123",
    "tickers": [],
    "confidence": 0.95
  },
  "route_hint": "/api/users/user123/portfolio",
  "facts": "Portfolio value: $125,430 (+5.2%), Top holdings: AAPL (25%), MSFT (20%), GOOGL (15%)",
  "latency_ms": 1250,
  "timestamp": "2024-12-19T15:30:00Z"
}
```

#### POST `/api/chat/classify`
**Purpose**: Classify user message intent without generating full response

**Request Model**: `Dict[str, str]`
```json
{
  "message": "What's the price of AAPL?"
}
```

**Response Model**: `Dict[str, Any]`
```json
{
  "intent": {
    "category": "FETCH_STOCK_PRICE",
    "tickers": ["AAPL"],
    "confidence": 0.92
  },
  "message": "What's the price of AAPL?"
}
```

### 3. User Management Routes

| Method | Path | Purpose | Request Model | Response Model | Example |
|--------|------|---------|---------------|----------------|---------|
| POST | `/api/users/` | Create new user | UserCreateRequest | UserResponse | User creation |
| GET | `/api/users/{user_id}` | Get user profile | None | UserResponse | User retrieval |
| PUT | `/api/users/{user_id}` | Update user profile | UserUpdateRequest | UserResponse | User update |
| GET | `/api/users/{user_id}/context` | Get user context | None | UserContextResponse | ML context |
| GET | `/api/users/{user_id}/portfolio` | Get user portfolio | None | PortfolioSummary | Portfolio data |
| POST | `/api/users/{user_id}/orders` | Place order | OrderRequest | OrderResponse | Order placement |
| POST | `/api/users/{user_id}/trade` | Execute trade | TradeActionRequest | TradeActionResponse | Trade execution |
| GET | `/api/users/{user_id}/orders` | Get user orders | None | List[OrderResponse] | Order history |

#### POST `/api/users/`
**Purpose**: Create a new user account

**Request Model**: `UserCreateRequest`
```python
class UserCreateRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: str = Field(..., regex=r'^[\w\.-]+@[\w\.-]+\.\w+$')
    initial_balance: Optional[Decimal] = Field(10000.00, ge=0)
```

**Response Model**: `UserResponse`
```python
class UserResponse(BaseModel):
    user_id: str
    username: str
    email: str
    balance: Decimal
    created_at: datetime
    updated_at: datetime
```

**Example Request**:
```json
{
  "username": "john_doe",
  "email": "john@example.com",
  "initial_balance": 25000.00
}
```

**Example Response**:
```json
{
  "user_id": "user_12345",
  "username": "john_doe",
  "email": "john@example.com",
  "balance": 25000.00,
  "created_at": "2024-12-19T15:30:00Z",
  "updated_at": "2024-12-19T15:30:00Z"
}
```

#### GET `/api/users/{user_id}/portfolio`
**Purpose**: Get comprehensive portfolio information for a user

**Path Parameters**: `user_id: str`

**Response Model**: `PortfolioSummary`
```python
class PortfolioSummary(BaseModel):
    user_id: str
    total_value: Decimal
    cash_balance: Decimal
    total_invested: Decimal
    total_gain_loss: Decimal
    total_gain_loss_percent: Decimal
    positions: List[PositionInfo]
    performance_metrics: Dict[str, Any]
```

**Example Response**:
```json
{
  "user_id": "user_12345",
  "total_value": 28500.00,
  "cash_balance": 3500.00,
  "total_invested": 25000.00,
  "total_gain_loss": 3500.00,
  "total_gain_loss_percent": 14.00,
  "positions": [
    {
      "ticker": "AAPL",
      "shares": 10,
      "avg_cost": 150.00,
      "current_price": 175.00,
      "market_value": 1750.00,
      "gain_loss": 250.00,
      "gain_loss_percent": 16.67
    }
  ],
  "performance_metrics": {
    "daily_change": 125.00,
    "weekly_change": 450.00,
    "monthly_change": 1200.00
  }
}
```

#### POST `/api/users/{user_id}/trade`
**Purpose**: Execute buy or sell trades

**Request Model**: `TradeActionRequest`
```python
class TradeActionRequest(BaseModel):
    ticker: str = Field(..., min_length=1, max_length=10)
    action: TradeAction = Field(..., description="BUY or SELL")
    shares: int = Field(..., ge=1, description="Number of shares")
    price_type: str = Field("market", description="market or limit")
    limit_price: Optional[Decimal] = None
```

**Response Model**: `TradeActionResponse`
```python
class TradeActionResponse(BaseModel):
    trade_id: str
    user_id: str
    ticker: str
    action: TradeAction
    shares: int
    price: Decimal
    total_amount: Decimal
    timestamp: datetime
    status: str
```

**Example Request**:
```json
{
  "ticker": "AAPL",
  "action": "BUY",
  "shares": 5,
  "price_type": "market"
}
```

**Example Response**:
```json
{
  "trade_id": "trade_67890",
  "user_id": "user_12345",
  "ticker": "AAPL",
  "action": "BUY",
  "shares": 5,
  "price": 175.25,
  "total_amount": 876.25,
  "timestamp": "2024-12-19T15:30:00Z",
  "status": "executed"
}
```

### 4. Recommendation Routes

| Method | Path | Purpose | Request Model | Response Model | Example |
|--------|------|---------|---------------|----------------|---------|
| POST | `/api/recommend/stock/{ticker}` | Get stock recommendation | None | StockRecommendation | Stock advice |
| GET | `/api/recommend/shortlist` | Get stock shortlist | None | ShortlistResponse | Top picks |
| POST | `/api/recommend/portfolio` | Get portfolio recommendation | UserContextRequest | PortfolioRecommendation | Portfolio advice |

#### POST `/api/recommend/stock/{ticker}`
**Purpose**: Get ML-powered stock recommendation for a specific ticker

**Path Parameters**: `ticker: str`

**Response Model**: `StockRecommendation`
```python
class StockRecommendation(BaseModel):
    ticker: str
    recommendation: str = Field(..., description="BUY, SELL, or HOLD")
    confidence: float = Field(..., ge=0.0, le=1.0)
    target_price: Optional[Decimal] = None
    stop_loss: Optional[Decimal] = None
    reasoning: str
    technical_indicators: Dict[str, Any]
    fundamental_analysis: Dict[str, Any]
```

**Example Response**:
```json
{
  "ticker": "AAPL",
  "recommendation": "BUY",
  "confidence": 0.78,
  "target_price": 185.00,
  "stop_loss": 165.00,
  "reasoning": "Strong technical indicators suggest upward momentum with support at 170. Recent earnings beat and positive guidance support bullish outlook.",
  "technical_indicators": {
    "rsi": 65.2,
    "macd": "bullish",
    "sma_50": 172.50,
    "sma_200": 168.75
  },
  "fundamental_analysis": {
    "pe_ratio": 28.5,
    "revenue_growth": 8.2,
    "profit_margin": 25.1
  }
}
```

#### GET `/api/recommend/shortlist`
**Purpose**: Get curated list of top stock recommendations

**Response Model**: `ShortlistResponse`
```python
class ShortlistResponse(BaseModel):
    shortlist: List[Dict[str, Any]]
    generated_at: datetime
    criteria: Dict[str, Any]
    market_conditions: str
```

**Example Response**:
```json
{
  "shortlist": [
    {
      "ticker": "AAPL",
      "score": 8.5,
      "recommendation": "BUY",
      "reason": "Strong fundamentals and technical momentum"
    },
    {
      "ticker": "MSFT",
      "score": 8.2,
      "recommendation": "BUY",
      "reason": "Cloud growth and AI integration"
    }
  ],
  "generated_at": "2024-12-19T15:30:00Z",
  "criteria": {
    "sectors": ["Technology", "Healthcare"],
    "market_cap_min": 10000000000,
    "risk_tolerance": "moderate"
  },
  "market_conditions": "bullish"
}
```

### 5. Data Fetching Routes

| Method | Path | Purpose | Request Model | Response Model | Example |
|--------|------|---------|---------------|----------------|---------|
| GET | `/api/fetch/price/{ticker}` | Get stock price | None | PriceResponse | Current price |
| GET | `/api/fetch/data/{ticker}` | Get comprehensive data | None | Dict | Full stock data |
| GET | `/api/fetch/news` | Get general news | None | List[NewsItemOut] | Market news |
| GET | `/api/fetch/news/{ticker}` | Get ticker news | None | List[NewsItemOut] | Stock news |

#### GET `/api/fetch/price/{ticker}`
**Purpose**: Get current stock price and basic market data

**Path Parameters**: `ticker: str`

**Response Model**: `PriceResponse`
```python
class PriceResponse(BaseModel):
    ticker: str
    current_price: Decimal
    change: Decimal
    change_percent: Decimal
    volume: Optional[int] = None
    market_cap: Optional[Decimal] = None
    last_updated: datetime
```

**Example Response**:
```json
{
  "ticker": "AAPL",
  "current_price": 175.25,
  "change": 2.15,
  "change_percent": 1.24,
  "volume": 45234567,
  "market_cap": 2750000000000,
  "last_updated": "2024-12-19T15:30:00Z"
}
```

#### GET `/api/fetch/news`
**Purpose**: Get general financial news

**Query Parameters**:
- `limit: int = 10` - Number of articles to return
- `category: str = "general"` - News category

**Response Model**: `List[NewsItemOut]`
```python
class NewsItemOut(BaseModel):
    title: str
    summary: str
    url: str
    source: str
    published_at: datetime
    sentiment: Optional[str] = None
```

**Example Response**:
```json
[
  {
    "title": "Fed Signals Potential Rate Cut in Q1 2024",
    "summary": "Federal Reserve officials hint at possible interest rate reduction amid economic concerns...",
    "url": "https://example.com/news/fed-rate-cut",
    "source": "Financial Times",
    "published_at": "2024-12-19T14:30:00Z",
    "sentiment": "neutral"
  }
]
```

### 6. Health Monitoring Routes

| Method | Path | Purpose | Request Model | Response Model | Example |
|--------|------|---------|---------------|----------------|---------|
| GET | `/api/health/` | Basic health check | None | HealthResponse | System status |
| GET | `/api/health/data` | Database health | None | Dict | DB status |
| GET | `/api/health/detailed` | Comprehensive health | None | Dict | Full system status |
| GET | `/api/health/llm` | LLM service health | None | Dict | LLM status |
| GET | `/api/health/metrics` | Performance metrics | None | Dict | System metrics |

#### GET `/api/health/detailed`
**Purpose**: Comprehensive system health check

**Response Model**: `Dict[str, Any]`

**Example Response**:
```json
{
  "status": "healthy",
  "timestamp": "2024-12-19T15:30:00Z",
  "version": "1.0.0",
  "environment": "development",
  "services": {
    "database": {
      "status": "healthy",
      "connection_pool": 8,
      "active_connections": 3
    },
    "llm": {
      "status": "healthy",
      "model": "deepseek-r1:1.5b",
      "response_time_ms": 1250
    },
    "external_apis": {
      "yfinance": "healthy",
      "newsapi": "healthy"
    }
  },
  "performance": {
    "cpu_usage": 45.2,
    "memory_usage": 67.8,
    "disk_usage": 23.1
  }
}
```

## Error Handling

All endpoints use consistent error handling with standardized error responses:

### Error Response Model
```python
class ErrorResponse(BaseModel):
    error: str
    error_type: str
    details: Optional[Dict[str, Any]] = None
    timestamp: datetime
```

### HTTP Status Code Mapping

| Error Type | HTTP Status | Description |
|------------|-------------|-------------|
| `ValidationError` | 400 | Invalid request parameters |
| `NotFoundError` | 404 | Resource not found |
| `RateLimitError` | 429 | Rate limit exceeded |
| `ProviderError` | 503 | External service unavailable |
| `InternalError` | 500 | Internal server error |

### Example Error Response
```json
{
  "error": "Invalid ticker symbol",
  "error_type": "ValidationError",
  "details": {
    "field": "ticker",
    "value": "INVALID",
    "constraint": "Must be valid stock symbol"
  },
  "timestamp": "2024-12-19T15:30:00Z"
}
```

## Authentication & Authorization

Currently, the API operates without authentication for development purposes. Future versions will include:

- JWT-based authentication
- Role-based access control
- API key management
- Rate limiting per user

## Rate Limiting

Rate limiting is implemented at the application level:

- **Chat endpoints**: 60 requests/minute per user
- **Data fetching**: 100 requests/minute per user
- **Trading operations**: 10 requests/minute per user

## OpenAPI Documentation

Interactive API documentation is available at:
- **Swagger UI**: `/api/docs`
- **ReDoc**: `/api/redoc`
- **OpenAPI JSON**: `/api/openapi.json`

## CORS Configuration

CORS is configured to allow requests from:
- `http://localhost:5173` (Frontend development)
- `http://localhost:3000` (Alternative frontend port)
- `http://127.0.0.1:5173` (Localhost variant)

Production CORS origins are configured via the `CORS_ORIGINS` environment variable.
