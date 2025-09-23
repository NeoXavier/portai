# API Endpoint Mapping

This document maps each API endpoint to its internal services, data sources, and dependencies.

## Endpoint Categories

### 1. Chat & Intent Processing

| Endpoint | Method | Purpose | Internal Service | Data Sources | Dependencies |
|----------|--------|---------|------------------|--------------|--------------|
| `/api/chat/` | POST | Process user chat messages | Chat Orchestrator | Database, LLM, All Services | Intent Service, LLM Client |
| `/api/chat/classify` | POST | Classify message intent | Intent Service | LLM Service | Ollama Client |

**Flow**: `Chat API → Chat Orchestrator → Intent Service → LLM → Service Layer → Response Generation`

### 2. Health & Monitoring

| Endpoint | Method | Purpose | Internal Service | Data Sources | Dependencies |
|----------|--------|---------|------------------|--------------|--------------|
| `/api/health/` | GET | Basic health check | Health Service | System metrics | None |
| `/api/health/data` | GET | Database health | Health Service | SQLite Database | Database connection |
| `/api/health/detailed` | GET | Comprehensive system health | Health Service | All services | All internal services |
| `/api/health/llm` | GET | LLM service health | Health Service | Ollama API | LLM Client |
| `/api/health/metrics` | GET | System performance metrics | Health Service | System monitoring | Process monitoring |

**Flow**: `Health API → Health Service → Service Probes → System Metrics`

### 3. Data Fetching

| Endpoint | Method | Purpose | Internal Service | Data Sources | Dependencies |
|----------|--------|---------|------------------|--------------|--------------|
| `/api/fetch/price/{ticker}` | GET | Get current stock price | Price Adapter | Yahoo Finance API | yfinance library |
| `/api/fetch/data/{ticker}` | GET | Get comprehensive stock data | Price Adapter | Yahoo Finance API | yfinance library |
| `/api/fetch/news` | GET | Get general financial news | News Adapter | NewsAPI.org | NewsAPI client |
| `/api/fetch/news/{ticker}` | GET | Get ticker-specific news | News Adapter | NewsAPI.org | NewsAPI client |

**Flow**: `Fetch API → Data Adapters → External APIs → Data Normalization → Response`

### 4. Recommendations

| Endpoint | Method | Purpose | Internal Service | Data Sources | Dependencies |
|----------|--------|---------|------------------|--------------|--------------|
| `/api/recommend/stock/{ticker}` | POST | Get stock recommendation | Recommender Service | ML Model, Market Data | Price Adapter, ML Engine |
| `/api/recommend/shortlist` | GET | Get curated stock list | Recommender Service | ML Model, Market Data | Shortlist Strategy, ML Engine |
| `/api/recommend/portfolio` | POST | Get portfolio recommendations | Recommender Service | User Portfolio, ML Model | User Service, Portfolio Data |

**Flow**: `Recommend API → Recommender Service → ML Models → Market Data → Strategy Engine`

### 5. User Management

| Endpoint | Method | Purpose | Internal Service | Data Sources | Dependencies |
|----------|--------|---------|------------------|--------------|--------------|
| `/api/users/` | POST | Create new user | User Service | Database | Database connection |
| `/api/users/{user_id}` | GET | Get user profile | User Service | Database | Database connection |
| `/api/users/{user_id}` | PUT | Update user profile | User Service | Database | Database connection |
| `/api/users/{user_id}/context` | GET | Get user context for ML | User Service | Database | Database connection |

**Flow**: `User API → User Service → Database → User Data Processing`

### 6. Portfolio Management

| Endpoint | Method | Purpose | Internal Service | Data Sources | Dependencies |
|----------|--------|---------|------------------|--------------|--------------|
| `/api/users/{user_id}/portfolio` | GET | Get user portfolio | Trading Service | Database | Portfolio calculations |
| `/api/users/{user_id}/orders` | GET | Get user orders | Trading Service | Database | Order history |
| `/api/users/{user_id}/orders` | POST | Place new order | Trading Service | Database | Order validation |
| `/api/users/{user_id}/trade` | POST | Execute trade | Trading Service | Database, Market Data | Trade validation, Price data |

**Flow**: `Portfolio API → Trading Service → Database → Portfolio Calculations`

## Service Dependencies Map

### Core Services and Their Dependencies

```
Chat Orchestrator
├── Intent Service
│   └── LLM Client (Ollama)
├── Recommender Service
│   ├── ML Models
│   ├── Price Adapter
│   └── Strategy Engine
├── User Service
│   └── Database
├── Trading Service
│   ├── Database
│   └── Price Adapter
└── Data Fetchers
    ├── Yahoo Finance API
    └── NewsAPI.org
```

### Data Flow Patterns

#### 1. Chat Request Flow
```
Frontend → Chat API → Chat Orchestrator → Intent Service → LLM
                                                      ↓
Response ← Chat API ← Chat Orchestrator ← Service Layer ← Data Sources
```

#### 2. Recommendation Flow
```
Frontend → Recommend API → Recommender Service → ML Models
                                                   ↓
Response ← Recommend API ← Recommender Service ← Market Data
```

#### 3. Data Fetching Flow
```
Frontend → Fetch API → Data Adapters → External APIs
                                        ↓
Response ← Fetch API ← Data Adapters ← Normalized Data
```

## External Dependencies

### Third-Party APIs
| Service | Purpose | Rate Limits | Fallback Strategy |
|---------|---------|-------------|-------------------|
| Yahoo Finance (yfinance) | Stock prices & market data | None | Cached data |
| NewsAPI.org | Financial news | 1000 requests/day | Cached news |
| Ollama (Local) | LLM processing | None | Mock LLM |

### Internal Dependencies
| Component | Dependencies | Failure Impact |
|-----------|--------------|----------------|
| Chat Orchestrator | All services | High - core functionality |
| Intent Service | LLM only | Medium - fallback to regex |
| Recommender Service | ML Models, Data | Medium - basic recommendations |
| User Service | Database only | High - user management |
| Trading Service | Database, Price data | High - trading operations |
| Data Fetchers | External APIs | Low - cached data available |

## Error Handling Strategy

### Service-Level Error Handling
- **LLM Unavailable**: Fallback to regex-based intent classification
- **External API Failure**: Return cached data with timestamp
- **Database Connection Lost**: Retry with exponential backoff
- **ML Model Error**: Return basic recommendations without ML

### Endpoint-Level Error Responses
- **400 Bad Request**: Invalid input parameters
- **404 Not Found**: Resource not found
- **500 Internal Server Error**: Service unavailable
- **503 Service Unavailable**: External dependency failure

## Performance Considerations

### Caching Strategy
- **Price Data**: 1-minute TTL for real-time accuracy
- **News Data**: 5-minute TTL for freshness
- **User Context**: Session-based caching
- **ML Predictions**: 15-minute TTL for computational efficiency

### Rate Limiting
- **Chat Endpoints**: 60 requests/minute per user
- **Data Fetching**: 100 requests/minute per user
- **Trading Operations**: 10 requests/minute per user

### Database Optimization
- **Indexed Queries**: User ID, ticker symbols, timestamps
- **Connection Pooling**: 10 concurrent connections
- **Query Optimization**: Prepared statements for frequent queries
