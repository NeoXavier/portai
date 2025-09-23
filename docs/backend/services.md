# Backend Services Documentation

This document describes the backend services, their responsibilities, dependencies, and interaction patterns in the PortAI system.

## Service Architecture Overview

The PortAI backend follows a service-oriented architecture with clear separation of concerns:

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│  Chat API       │    │  User API       │    │  Recommend API  │
└─────────┬───────┘    └─────────┬───────┘    └─────────┬───────┘
          │                      │                      │
          ▼                      ▼                      ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│ ChatOrchestrator│    │  UserService    │    │RecommenderService│
└─────────┬───────┘    └─────────┬───────┘    └─────────┬───────┘
          │                      │                      │
          ▼                      ▼                      ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│  IntentService  │    │ TradingService  │    │  Strategy3M     │
└─────────┬───────┘    └─────────┬───────┘    └─────────┬───────┘
          │                      │                      │
          ▼                      ▼                      ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   LLM Client    │    │   Repositories  │    │  Data Adapters  │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

## Core Services

### 1. ChatOrchestrator

**Purpose**: Central orchestration service that coordinates chat interactions and routes requests to appropriate services.

**Location**: `backend/services/chat_orchestrator.py`

**Responsibilities**:
- Route user messages through intent classification
- Coordinate service calls based on classified intent
- Generate contextual responses using RAG (Retrieval-Augmented Generation)
- Manage request timing and latency tracking
- Provide route hints for frontend navigation

**Dependencies**:
- `IntentService` - For intent classification
- `LLMClient` - For response generation
- `RecommenderService` - For stock and portfolio recommendations
- `UserService` - For user context and portfolio data
- `TradingService` - For trade execution
- `PriceAdapter` - For market data
- `NewsAdapter` - For news data

**Key Methods**:

#### `route(message: str, user_context: Dict, request_id: str) -> ChatResponse`
Main orchestration method that processes user messages.

**Flow**:
1. Classify intent using `IntentService`
2. Validate required fields for the intent
3. Collect facts from appropriate services
4. Generate response using LLM with RAG context
5. Return structured response with route hints

**Example**:
```python
# Input
message = "Show me my portfolio performance"
user_context = {"user_id": "user123"}

# Process
response = chat_orchestrator.route(message, user_context, "req_001")

# Output
ChatResponse(
    answer="Your portfolio has gained 5.2% this month...",
    intent=IntentResult(category="USER_PORTFOLIO", user_id="user123"),
    route_hint="/api/users/user123/portfolio",
    facts="Portfolio value: $125,430 (+5.2%)",
    latency_ms=1250
)
```

#### `_collect_facts(intent: IntentResult, user_context: Dict, request_id: str) -> str`
Collects relevant facts from services based on intent.

**Intent Routing**:
- `STOCK_RECOMMENDATION` → `RecommenderService.stock_recommend()`
- `PORTFOLIO_RECOMMENDATION` → `RecommenderService.portfolio_recommend()`
- `SHORTLIST` → `RecommenderService.shortlist()`
- `FETCH_NEWS` → `NewsAdapter.fetch_news()`
- `FETCH_STOCK_PRICE` → `PriceAdapter.fetch_price()`
- `USER_PORTFOLIO` → `UserService.load_user_context()`
- `USER_TRADE` → `TradingService.execute_trade()`

### 2. IntentService

**Purpose**: Classifies user messages into specific intent categories using LLM and regex fallback.

**Location**: `backend/services/intent.py`

**Responsibilities**:
- LLM-based intent classification with system prompts
- Regex fallback for reliability
- Extract structured data (tickers, user_id, quantities)
- Provide confidence scores for classifications

**Dependencies**:
- `LLMClient` - Primary classification method
- Regex patterns - Fallback classification

**Intent Categories**:
- `STOCK_RECOMMENDATION` - Get stock advice
- `PORTFOLIO_RECOMMENDATION` - Portfolio optimization
- `SHORTLIST` - Curated stock list
- `FETCH_NEWS` - General financial news
- `FETCH_NEWS_TICKER` - Stock-specific news
- `FETCH_STOCK_PRICE` - Current stock prices
- `USER_PORTFOLIO` - User portfolio information
- `USER_TRADE` - Execute trades
- `USER_ORDER` - Place limit orders
- `UNKNOWN` - Unrecognized queries

**Key Methods**:

#### `classify(message: str, request_id: str, user_context: Dict) -> IntentResult`
Classifies user message into intent with extracted fields.

**Example**:
```python
# Input
message = "What's the price of AAPL?"
user_context = {"user_id": "user123"}

# Process
intent = intent_service.classify(message, "req_001", user_context)

# Output
IntentResult(
    category="FETCH_STOCK_PRICE",
    tickers=["AAPL"],
    user_id="user123",
    confidence=0.92
)
```

### 3. RecommenderService

**Purpose**: Provides ML-powered stock and portfolio recommendations using strategy engines.

**Location**: `backend/services/recommender_service.py`

**Responsibilities**:
- Generate stock recommendations using Strategy3M
- Create portfolio optimization suggestions
- Provide curated stock shortlists
- Integrate ML models with market data

**Dependencies**:
- `Strategy3M` - Core recommendation engine
- `PriceFetcherAdapter` - Market data source
- `get_shortlist` - Shortlist generation

**Key Methods**:

#### `stock_recommend(ticker: str, user: UserContext = None) -> EntryPlan`
Generates stock recommendation for a specific ticker.

**Flow**:
1. Load market data for ticker
2. Run Strategy3M evaluation
3. Generate EntryPlan with recommendation
4. Set ticker in the plan

**Example**:
```python
# Input
ticker = "AAPL"

# Process
recommendation = recommender_service.stock_recommend(ticker)

# Output
EntryPlan(
    ticker="AAPL",
    action="BUY",
    side="long",
    shares=10,
    entry=175.00,
    tp=185.00,
    sl=165.00,
    reason="Strong technical indicators suggest upward momentum",
    meta_proba=0.78
)
```

#### `portfolio_recommend(user_context: UserContext) -> Dict`
Generates portfolio optimization recommendations.

**Returns**:
```python
{
    "sells": ["TICKER1", "TICKER2"],      # Stocks to sell
    "adds": ["TICKER3", "TICKER4"],       # Add to positions
    "buys": ["TICKER5", "TICKER6"]        # New positions
}
```

#### `shortlist(shortlist_n: int = 10, universe_kind: str = "default") -> Dict`
Generates curated list of top stock recommendations.

### 4. UserService

**Purpose**: Manages user profiles, portfolios, and context for ML recommendations.

**Location**: `backend/services/user_service.py`

**Responsibilities**:
- Load user profiles and preferences
- Build comprehensive user context for ML
- Manage portfolio holdings and transactions
- Provide user data for recommendations

**Dependencies**:
- `UsersRepo` - User profile data
- `HoldingsRepo` - Portfolio holdings
- `OrdersRepo` - Transaction history

**Key Methods**:

#### `load_user_context(user_id: str) -> UserContext`
Loads comprehensive user context for ML recommendations.

**Flow**:
1. Get user profile data
2. Load current holdings
3. Calculate portfolio metrics
4. Build UserContext object

**Example**:
```python
# Input
user_id = "user123"

# Process
context = user_service.load_user_context(user_id)

# Output
UserContext(
    user_id="user123",
    cash=5000.00,
    total_value=25000.00,
    positions={
        "AAPL": PositionInfo(
            shares=10,
            avg_cost=150.00,
            current_price=175.00
        )
    },
    risk_tolerance="moderate"
)
```

### 5. TradingService

**Purpose**: Handles trade execution, order management, and portfolio operations.

**Location**: `backend/services/trading_service.py`

**Responsibilities**:
- Execute buy/sell trades
- Manage limit orders
- Validate trade requests
- Update portfolio holdings
- Calculate trade costs and fees

**Dependencies**:
- `HoldingsRepo` - Portfolio data
- `OrdersRepo` - Order management
- `UsersRepo` - User balance
- `PriceAdapter` - Current market prices

**Key Methods**:

#### `execute_trade(user_id: str, ticker: str, action: str, shares: int, price_type: str) -> TradeResult`
Executes buy or sell trades with validation.

**Flow**:
1. Validate user balance and holdings
2. Fetch current market price
3. Calculate trade costs
4. Execute trade if valid
5. Update portfolio and user balance
6. Record transaction

### 6. LLM Service (Ollama Client)

**Purpose**: Provides interface to Ollama LLM service for intent classification and response generation.

**Location**: `backend/services/llm_client_ollama.py`

**Responsibilities**:
- Connect to Ollama server
- Send chat requests with proper formatting
- Handle timeouts and errors
- Provide fallback mechanisms

**Dependencies**:
- Ollama server (local or remote)
- DeepSeek-R1 model

**Configuration**:
- `OLLAMA_HOST` - Server URL (default: http://127.0.0.1:11434)
- `LLM_MODEL` - Model name (default: deepseek-r1:1.5b)
- `LLM_TIMEOUT_S` - Request timeout (default: 30s)

## Data Adapters

### PriceFetcherAdapter

**Purpose**: Fetches and normalizes market data from Yahoo Finance.

**Location**: `backend/data/price_adapter.py`

**Responsibilities**:
- Fetch real-time stock prices
- Normalize data format
- Handle API errors and timeouts
- Cache data for performance

**Methods**:
- `load_single_df(ticker)` - Load data for single ticker
- `fetch_price(ticker)` - Get current price
- `fetch_comprehensive_data(ticker)` - Full market data

### NewsAdapter

**Purpose**: Fetches financial news from NewsAPI.org.

**Location**: `backend/data/fetch.py`

**Responsibilities**:
- Fetch general financial news
- Get ticker-specific news
- Normalize news format
- Handle API rate limits

**Methods**:
- `fetch_news(limit=10)` - General financial news
- `fetch_company_news(ticker, limit=10)` - Company-specific news

## Service Dependencies Graph

```mermaid
graph TD
    A[ChatOrchestrator] --> B[IntentService]
    A --> C[RecommenderService]
    A --> D[UserService]
    A --> E[TradingService]
    A --> F[PriceAdapter]
    A --> G[NewsAdapter]
    
    B --> H[LLMClient]
    C --> I[Strategy3M]
    C --> F
    D --> J[UsersRepo]
    D --> K[HoldingsRepo]
    D --> L[OrdersRepo]
    E --> J
    E --> K
    E --> L
    E --> F
    
    H --> M[Ollama Server]
    F --> N[Yahoo Finance]
    G --> O[NewsAPI]
```

## Service Lifecycle

### 1. Initialization
Services are initialized with their dependencies:
```python
# Service initialization
chat_orchestrator = ChatOrchestrator()
user_service = UserService()
recommender_service = RecommenderService()
```

### 2. Dependency Injection
Services receive their dependencies through constructor injection:
```python
class ChatOrchestrator:
    def __init__(self):
        self.intent_service = intent_service
        self.llm_client = llm_client
        self.recommender_service = RecommenderService()
        # ... other dependencies
```

### 3. Request Processing
Services process requests through their public methods:
```python
# Request flow
request → ChatOrchestrator.route() → IntentService.classify() → Service.collect_facts() → LLM.generate_response()
```

## Error Handling

### Service-Level Errors
Each service handles errors appropriately:

- **LLM Errors**: Fallback to regex classification
- **External API Errors**: Return cached data or error messages
- **Database Errors**: Retry with exponential backoff
- **Validation Errors**: Return structured error responses

### Error Propagation
Errors are propagated up the service chain with context:
```python
try:
    result = service.method()
except ServiceError as e:
    logger.error(f"Service error: {e}")
    raise HTTPException(status_code=503, detail=str(e))
```

## Performance Considerations

### Caching Strategy
- **Price Data**: 1-minute TTL for real-time accuracy
- **News Data**: 5-minute TTL for freshness
- **User Context**: Session-based caching
- **ML Predictions**: 15-minute TTL for computational efficiency

### Async Processing
- Non-blocking operations where possible
- Background tasks for data updates
- Connection pooling for database operations

### Resource Management
- Connection pooling for external APIs
- Memory management for large datasets
- CPU optimization for ML computations

## Testing Strategy

### Unit Tests
Each service has comprehensive unit tests:
- `test_chat_orchestrator.py`
- `test_intent_service.py`
- `test_recommender_service.py`
- `test_user_service.py`
- `test_trading_service.py`

### Integration Tests
Service interaction tests:
- `test_e2e.py` - End-to-end workflows
- `test_ollama_integration.py` - LLM integration
- `test_user_management_integration.py` - User workflows

### Mock Services
Development and testing use mock services:
- `MockLLMClient` - For LLM operations
- Mock data adapters for external APIs
- In-memory database for testing

## Configuration

### Environment Variables
Services are configured through environment variables:
- `DATABASE_URL` - Database connection
- `OLLAMA_HOST` - LLM service URL
- `NEWSAPI_KEY` - News API authentication
- `CORS_ORIGINS` - Frontend origins

### Service Configuration
Each service has configurable parameters:
- Timeouts and retry attempts
- Cache TTL values
- Rate limiting parameters
- Model parameters

## Monitoring and Observability

### Logging
Services use structured logging:
```python
logger.info(f"Processing request: {request_id}")
logger.error(f"Service error: {error}")
```

### Metrics
Key metrics tracked:
- Request latency per service
- Error rates and types
- Cache hit rates
- External API response times

### Health Checks
Services provide health check endpoints:
- `/api/health/llm` - LLM service status
- `/api/health/data` - Database connectivity
- `/api/health/detailed` - Comprehensive system health
