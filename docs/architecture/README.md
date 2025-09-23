# PortAI System Architecture Documentation

This directory contains comprehensive system architecture documentation for the PortAI financial advisor chatbot.

## 📋 Documentation Overview

### Core Documents
- **[System Overview](system_overview.md)** - Complete system explanation with component descriptions and architecture patterns
- **[Endpoint Mapping](endpoint_mapping.md)** - Detailed mapping of all API endpoints to internal services and data sources
- **[Traceability Matrix](traceability.md)** - Comprehensive feature-to-module mapping with test coverage and configurations
- **[Environment Variables](environment_variables.md)** - Complete environment variable documentation for all components

### Visual Diagrams
- **[Context Diagram](diagrams/context.mmd)** - System component relationships and data flow
- **[Chat Sequence Diagram](diagrams/chat_sequence.mmd)** - Detailed chat flow from user query to response

## 🏗️ System Architecture

### High-Level Architecture
```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Frontend      │    │   Backend API   │    │   LLM Service   │
│   (React/TS)    │◄──►│   (FastAPI)     │◄──►│   (Ollama)      │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                │
                                ▼
                       ┌─────────────────┐
                       │   Data Layer    │
                       │   (SQLite +     │
                       │   External APIs)│
                       └─────────────────┘
```

### Component Responsibilities

| Component | Technology | Purpose |
|-----------|------------|---------|
| **Frontend** | React + TypeScript + Vite | User interface and interaction |
| **Backend API** | FastAPI + Python | Business logic and orchestration |
| **LLM Service** | Ollama + DeepSeek-R1 | Natural language processing |
| **Database** | SQLite + SQLAlchemy | Data persistence and caching |
| **Data Fetchers** | yfinance + NewsAPI | External data integration |
| **ML Engine** | Python + scikit-learn | Predictive analytics |

## 🔄 Key Data Flows

### 1. Chat Request Flow
1. User submits natural language query
2. Frontend sends request to `/api/chat/`
3. Backend classifies intent using LLM
4. System routes to appropriate service
5. Service generates response with RAG
6. Natural language answer returned to user

### 2. Portfolio Management Flow
1. User requests portfolio information
2. System retrieves user holdings from database
3. Fetches current market data
4. Calculates performance metrics
5. Generates recommendations using ML
6. Returns formatted portfolio data

### 3. Trading Execution Flow
1. User requests buy/sell operation
2. System validates user balance and holdings
3. Fetches current market prices
4. Executes trade through trading service
5. Updates portfolio in database
6. Confirms trade execution to user

## 📊 Intent Categories

The system supports 10 intent categories:

| Intent | Endpoint | Service | Purpose |
|--------|----------|---------|---------|
| `STOCK_RECOMMENDATION` | `POST /api/recommend/stock/{ticker}` | RecommenderService | ML-powered stock advice |
| `PORTFOLIO_RECOMMENDATION` | `POST /api/recommend/portfolio` | RecommenderService | Portfolio optimization |
| `SHORTLIST` | `GET /api/recommend/shortlist` | RecommenderService | Curated stock list |
| `FETCH_NEWS` | `GET /api/fetch/news` | NewsAdapter | Financial news |
| `FETCH_NEWS_TICKER` | `GET /api/fetch/news/{ticker}` | NewsAdapter | Ticker-specific news |
| `FETCH_STOCK_PRICE` | `GET /api/fetch/price/{ticker}` | PriceAdapter | Current stock prices |
| `USER_PORTFOLIO` | `GET /api/users/{user_id}/portfolio` | TradingService | Portfolio overview |
| `USER_TRADE` | `POST /api/users/{user_id}/trade` | TradingService | Execute trades |
| `USER_ORDER` | `POST /api/users/{user_id}/orders` | TradingService | Place limit orders |
| `UNKNOWN` | `POST /api/chat/` | ChatOrchestrator | Handle unrecognized queries |

## 🧪 Test Coverage

### Test Categories
- **Unit Tests**: Individual component testing
- **Integration Tests**: Service interaction testing
- **E2E Tests**: Complete user flow testing
- **Performance Tests**: Load and stress testing

### Test Files
- `test_chat_api.py` - Chat endpoint testing
- `test_chat_orchestrator.py` - Chat orchestration testing
- `test_intent_service.py` - Intent classification testing
- `test_recommender_service.py` - Recommendation engine testing
- `test_trading_service.py` - Trading operations testing
- `test_user_service.py` - User management testing
- `test_news_adapter.py` - News fetching testing
- `test_ollama_client.py` - LLM integration testing

## ⚙️ Configuration

### Environment-Specific Configs
- **Development**: Hot reload, debug mode, mock services
- **Production**: Optimized builds, security, monitoring
- **Testing**: Mock external APIs, test database
- **Docker**: Container orchestration, service discovery

### Key Environment Variables
- `DATABASE_URL` - Database connection string
- `OLLAMA_HOST` - LLM service URL
- `CORS_ORIGINS` - Allowed frontend origins
- `NEWSAPI_KEY` - News API authentication
- `SECRET_KEY` - JWT signing key (production)

## 🚀 Deployment

### Development Setup
```bash
# Using Docker Compose
make up

# Local development
make local-setup
make local-dev
```

### Production Deployment
```bash
# Build and deploy
make prod-build
make prod-up
```

### Health Monitoring
- **Health Checks**: `/api/health/` endpoints
- **Metrics**: Performance and usage analytics
- **Logging**: Structured logging with rotation
- **Alerting**: Error rate and service availability

## 🔒 Security Considerations

### Authentication & Authorization
- JWT-based authentication
- Role-based access control
- API rate limiting
- Input validation and sanitization

### Data Protection
- User data encryption
- Secure API communication
- Audit trail logging
- Privacy compliance

### External API Security
- API key rotation
- Rate limit management
- Circuit breaker patterns
- Graceful degradation

## 📈 Performance Optimization

### Caching Strategy
- **Price Data**: 1-minute TTL for real-time accuracy
- **News Data**: 5-minute TTL for freshness
- **User Context**: Session-based caching
- **ML Predictions**: 15-minute TTL for efficiency

### Scalability Patterns
- Horizontal scaling with load balancing
- Database connection pooling
- Asynchronous processing
- CDN integration for static assets

## 🔧 Maintenance

### Regular Tasks
- Database backup and recovery
- Log rotation and cleanup
- Security updates and patches
- Performance monitoring and optimization

### Documentation Updates
- Keep architecture docs current
- Update API documentation
- Maintain deployment guides
- Review and update security policies

## 📞 Support

### Troubleshooting
- Check health endpoints for service status
- Review logs for error patterns
- Verify environment configuration
- Test external API connectivity

### Development Resources
- API documentation: `/docs` endpoint
- Health dashboard: `/api/health/detailed`
- System metrics: `/api/health/metrics`
- Chat logs: Database `chat_logs` table

---

**Last Updated**: December 19, 2024  
**Version**: 1.0.0  
**Maintainer**: PortAI Development Team
