# Feature Traceability Matrix

This document provides a comprehensive traceability matrix linking features, intent categories, endpoints, modules, tests, and configurations.

## Intent Categories to Features Mapping

| Intent Category | Feature Description | Endpoint | Internal Service | Data Sources | Test Files | Config Files |
|----------------|-------------------|----------|------------------|--------------|------------|--------------|
| **STOCK_RECOMMENDATION** | Get ML-powered stock recommendations | `POST /api/recommend/stock/{ticker}` | RecommenderService | ML Model, Yahoo Finance | `test_recommender_service.py` | `backend/requirements.txt` |
| **PORTFOLIO_RECOMMENDATION** | Get personalized portfolio optimization | `POST /api/recommend/portfolio` | RecommenderService | User Portfolio, ML Model | `test_recommender_service.py` | `backend/requirements.txt` |
| **SHORTLIST** | Get curated list of top stocks | `GET /api/recommend/shortlist` | RecommenderService | ML Model, Market Data | `test_recommender_service.py` | `backend/requirements.txt` |
| **FETCH_NEWS** | Get general financial news | `GET /api/fetch/news` | NewsAdapter | NewsAPI.org | `test_news_adapter.py`, `test_news_routes.py` | `backend/requirements.txt` |
| **FETCH_NEWS_TICKER** | Get ticker-specific news | `GET /api/fetch/news/{ticker}` | NewsAdapter | NewsAPI.org | `test_news_adapter.py`, `test_news_routes.py` | `backend/requirements.txt` |
| **FETCH_STOCK_PRICE** | Get current stock price | `GET /api/fetch/price/{ticker}` | PriceAdapter | Yahoo Finance | `test_news_adapter.py` | `backend/requirements.txt` |
| **USER_PORTFOLIO** | View user's portfolio | `GET /api/users/{user_id}/portfolio` | TradingService | Database | `test_trading_service.py` | `backend/db/` |
| **USER_TRADE** | Execute buy/sell trades | `POST /api/users/{user_id}/trade` | TradingService | Database, Market Data | `test_trading_service.py` | `backend/db/` |
| **USER_ORDER** | Place limit orders | `POST /api/users/{user_id}/orders` | TradingService | Database | `test_trading_service.py` | `backend/db/` |
| **UNKNOWN** | Handle unrecognized queries | `POST /api/chat/` | ChatOrchestrator | LLM Service | `test_chat_orchestrator.py` | `backend/services/` |

## Core Modules Traceability

### 1. Chat System
| Module | Purpose | Files | Dependencies | Tests | Config |
|--------|---------|-------|--------------|-------|--------|
| **Chat Orchestrator** | Route requests and coordinate responses | `backend/services/chat_orchestrator.py` | Intent Service, All Services | `test_chat_orchestrator.py` | Environment variables |
| **Intent Service** | Classify user queries | `backend/services/intent.py` | LLM Client | `test_intent_service.py` | `backend/prompts/intent_ollama.txt` |
| **Chat API** | Handle chat requests | `backend/app/api/chat.py` | Chat Orchestrator | `test_chat_api.py` | `backend/app/main.py` |

### 2. Recommendation Engine
| Module | Purpose | Files | Dependencies | Tests | Config |
|--------|---------|-------|--------------|-------|--------|
| **Recommender Service** | Generate stock/portfolio recommendations | `backend/services/recommender_service.py` | ML Models, Price Data | `test_recommender_service.py` | `backend/requirements.txt` |
| **ML Models** | Predictive analytics | `backend/strategy/` | Market Data | Integration tests | Model configs |
| **Strategy Engine** | Trading strategies | `backend/strategy/` | ML Models | Strategy tests | Strategy configs |

### 3. Data Management
| Module | Purpose | Files | Dependencies | Tests | Config |
|--------|---------|-------|--------------|-------|--------|
| **Price Adapter** | Fetch market data | `backend/data/price_adapter.py` | yfinance | `test_news_adapter.py` | `backend/requirements.txt` |
| **News Adapter** | Fetch financial news | `backend/data/fetch.py` | NewsAPI | `test_news_adapter.py` | API keys |
| **User Service** | Manage user profiles | `backend/services/user_service.py` | Database | `test_user_service.py` | `backend/db/` |

### 4. Trading System
| Module | Purpose | Files | Dependencies | Tests | Config |
|--------|---------|-------|--------------|-------|--------|
| **Trading Service** | Execute trades and manage orders | `backend/services/trading_service.py` | Database, Price Data | `test_trading_service.py` | `backend/db/` |
| **Portfolio Management** | Track holdings and performance | `backend/services/trading_service.py` | Database | `test_trading_service.py` | `backend/db/` |

### 5. LLM Integration
| Module | Purpose | Files | Dependencies | Tests | Config |
|--------|---------|-------|--------------|-------|--------|
| **LLM Client** | Interface with Ollama | `backend/services/llm_client_ollama.py` | Ollama Server | `test_ollama_client.py` | Ollama config |
| **Mock LLM** | Development fallback | `backend/services/mock_llm_client.py` | None | Integration tests | Environment flags |

## Frontend Components Traceability

| Component | Purpose | Files | API Endpoints | Tests | Config |
|-----------|---------|-------|---------------|-------|--------|
| **Chat Interface** | Main chat UI | `frontend/src/components/ChatView.tsx` | `/api/chat/` | Frontend tests | `frontend/vite.config.ts` |
| **Portfolio Dashboard** | Portfolio overview | `frontend/src/components/Portfolio.tsx` | `/api/users/{id}/portfolio` | Component tests | `frontend/package.json` |
| **Trading Interface** | Execute trades | `frontend/src/components/Trading.tsx` | `/api/users/{id}/trade` | Component tests | `frontend/package.json` |
| **News Widget** | Display news | `frontend/src/components/NewsWidget.tsx` | `/api/fetch/news` | Component tests | `frontend/package.json` |
| **Price Widget** | Display stock prices | `frontend/src/components/PriceWidget.tsx` | `/api/fetch/price/{ticker}` | Component tests | `frontend/package.json` |

## Database Schema Traceability

| Table | Purpose | Related Services | Test Coverage | Migration Files |
|-------|---------|------------------|---------------|-----------------|
| **users** | User profiles | User Service | `test_user_service.py` | `backend/db/init_schema.py` |
| **portfolios** | Holdings and transactions | Trading Service | `test_trading_service.py` | `backend/db/init_schema.py` |
| **market_data** | Cached price data | Price Adapter | Integration tests | `backend/db/init_schema.py` |
| **chat_logs** | Conversation history | Chat Orchestrator | `test_chat_orchestrator.py` | `backend/db/init_schema.py` |

## Configuration Files Traceability

| Config File | Purpose | Affected Components | Environment |
|-------------|---------|-------------------|-------------|
| `backend/requirements.txt` | Python dependencies | All backend services | Development/Production |
| `frontend/package.json` | Node.js dependencies | All frontend components | Development/Production |
| `docker-compose.yml` | Service orchestration | All services | Development |
| `docker-compose.prod.yml` | Production deployment | All services | Production |
| `backend/.env` | Backend environment | Backend services | Development |
| `frontend/.env` | Frontend environment | Frontend components | Development |

## Test Coverage Matrix

| Feature Category | Unit Tests | Integration Tests | E2E Tests | Coverage Status |
|------------------|------------|-------------------|-----------|-----------------|
| **Chat System** | ✅ Intent Service<br/>✅ Chat Orchestrator | ✅ Chat API | ✅ E2E Integration | Complete |
| **Recommendations** | ✅ Recommender Service | ✅ ML Integration | ✅ E2E Integration | Complete |
| **Data Fetching** | ✅ News Adapter<br/>✅ Price Adapter | ✅ External APIs | ✅ E2E Integration | Complete |
| **User Management** | ✅ User Service | ✅ Database | ✅ E2E Integration | Complete |
| **Trading System** | ✅ Trading Service | ✅ Portfolio Management | ✅ E2E Integration | Complete |
| **LLM Integration** | ✅ LLM Client | ✅ Ollama Integration | ✅ E2E Integration | Complete |

## Deployment Configuration Traceability

| Deployment Target | Config Files | Services | Environment Variables |
|-------------------|--------------|----------|----------------------|
| **Development (Docker)** | `docker-compose.yml` | All services | `.env` files |
| **Development (Local)** | `scripts/start-*.sh` | All services | Local environment |
| **Production (Docker)** | `docker-compose.prod.yml` | All services | Production `.env` |
| **CI/CD** | GitHub Actions | Test services | CI environment |

## Feature Dependencies

### Critical Path Features
1. **Chat Interface** → **Intent Classification** → **Service Routing** → **Response Generation**
2. **Portfolio Management** → **User Service** → **Trading Service** → **Database**
3. **Recommendations** → **ML Models** → **Market Data** → **Strategy Engine**

### Optional Features
1. **News Widget** → **News Adapter** → **NewsAPI** (can fail gracefully)
2. **Price Widget** → **Price Adapter** → **Yahoo Finance** (can use cached data)
3. **Mock LLM** → **LLM Client** (development fallback)

## Quality Gates

| Feature | Unit Test Coverage | Integration Test Coverage | Performance Requirements | Security Requirements |
|---------|-------------------|---------------------------|-------------------------|----------------------|
| **Chat System** | >90% | ✅ All endpoints | <2s response time | Input validation |
| **Trading System** | >95% | ✅ All operations | <1s trade execution | Transaction security |
| **Data Fetching** | >85% | ✅ All adapters | <5s data retrieval | API key protection |
| **User Management** | >90% | ✅ All CRUD operations | <500ms response | Data encryption |

## Monitoring and Observability

| Component | Metrics | Logging | Health Checks | Alerting |
|-----------|---------|---------|---------------|----------|
| **Chat API** | Request latency, success rate | Request/response logs | `/api/health/` | Error rate >5% |
| **LLM Service** | Response time, token usage | Classification logs | `/api/health/llm` | Service unavailable |
| **Database** | Query performance, connections | Query logs | `/api/health/data` | Connection failures |
| **External APIs** | Response time, error rate | API call logs | Circuit breakers | Rate limit exceeded |

## Risk Assessment

| Risk Category | Impact | Probability | Mitigation | Monitoring |
|---------------|--------|-------------|------------|------------|
| **LLM Service Down** | High | Medium | Mock LLM fallback | Health checks |
| **External API Failure** | Medium | High | Cached data fallback | Circuit breakers |
| **Database Corruption** | High | Low | Regular backups | Data integrity checks |
| **High Load** | Medium | Medium | Auto-scaling | Performance metrics |

## Compliance and Security

| Requirement | Implementation | Verification | Documentation |
|-------------|----------------|--------------|---------------|
| **Data Privacy** | User data encryption | Security audits | Privacy policy |
| **Financial Compliance** | Transaction logging | Compliance reviews | Audit trails |
| **API Security** | JWT authentication | Security testing | Security docs |
| **Input Validation** | Pydantic models | Unit tests | API documentation |
