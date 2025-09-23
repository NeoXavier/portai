# PortAI System Architecture Overview

## System Purpose
PortAI is a comprehensive financial advisor chatbot that provides personalized investment advice through natural language interactions. The system combines real-time market data, machine learning predictions, and large language model capabilities to deliver actionable financial insights.

## Core Capabilities
- **Real-time Market Data**: Live stock prices, market trends, and financial news
- **Intelligent Recommendations**: ML-powered stock recommendations and portfolio optimization
- **Portfolio Management**: Track holdings, execute trades, and monitor performance
- **Natural Language Interface**: Conversational AI that understands financial queries
- **Personalized Advice**: User-specific portfolio analysis and trading suggestions

## System Components

### 1. Frontend (React/TypeScript)
**Purpose**: User interface and interaction layer
- **Technology**: Vite + React + TypeScript + Tailwind CSS
- **Responsibilities**:
  - Chat interface for natural language queries
  - Portfolio dashboard and trading screens
  - Real-time data visualization widgets
  - User authentication and session management
- **Key Features**:
  - Responsive chat interface with dynamic widgets
  - Portfolio overview with holdings and performance metrics
  - News feed integration
  - Trading execution interface

### 2. Backend API (FastAPI/Python)
**Purpose**: Core business logic and API orchestration
- **Technology**: FastAPI + SQLAlchemy + Uvicorn
- **Responsibilities**:
  - RESTful API endpoints for all frontend interactions
  - Intent classification and request routing
  - Service orchestration and data aggregation
  - Authentication and authorization
- **Key Services**:
  - Chat Orchestrator: Routes user queries to appropriate services
  - Intent Service: Classifies user intent using LLM
  - Recommender Service: Generates stock and portfolio recommendations
  - User Service: Manages user profiles and preferences
  - Trading Service: Handles buy/sell operations

### 3. Database Layer (SQLite)
**Purpose**: Data persistence and caching
- **Technology**: SQLite with SQLAlchemy ORM
- **Responsibilities**:
  - User profiles and authentication data
  - Portfolio holdings and transaction history
  - Market data caching and historical records
  - Chat logs and interaction history
- **Key Tables**:
  - `users`: User profiles and preferences
  - `portfolios`: User holdings and transactions
  - `market_data`: Cached price and volume data
  - `chat_logs`: Conversation history and analytics

### 4. LLM Service (Ollama)
**Purpose**: Natural language understanding and generation
- **Technology**: Ollama with DeepSeek-R1 model
- **Responsibilities**:
  - Intent classification from user queries
  - Natural language response generation
  - RAG (Retrieval-Augmented Generation) for contextual responses
  - Financial knowledge integration
- **Key Features**:
  - Multi-intent classification (stock queries, portfolio management, news requests)
  - Context-aware response generation
  - Fallback mechanisms for service unavailability

### 5. Data Fetchers
**Purpose**: External data integration
- **Technology**: Python with yfinance and NewsAPI
- **Responsibilities**:
  - Real-time stock price fetching
  - Financial news aggregation
  - Market data normalization and caching
  - Data quality validation and error handling
- **Data Sources**:
  - Yahoo Finance API for stock prices and market data
  - NewsAPI for financial news and market updates
  - Custom data validation and normalization

### 6. Machine Learning Engine
**Purpose**: Predictive analytics and recommendations
- **Technology**: Python with scikit-learn and pandas
- **Responsibilities**:
  - Stock price prediction models
  - Portfolio optimization algorithms
  - Risk assessment and recommendation scoring
  - Backtesting and model validation
- **Key Features**:
  - LSTM-based time series forecasting
  - Portfolio rebalancing recommendations
  - Risk-adjusted return optimization
  - Multi-factor stock scoring system

## System Architecture Patterns

### 1. Microservices Architecture
- **Service Separation**: Each component has distinct responsibilities
- **API-First Design**: All services communicate via well-defined APIs
- **Independent Scaling**: Components can be scaled independently
- **Fault Isolation**: Service failures don't cascade across the system

### 2. Event-Driven Architecture
- **Asynchronous Processing**: Non-blocking operations for better performance
- **Real-time Updates**: Live data streaming and instant notifications
- **Decoupled Components**: Services communicate through events and messages

### 3. RAG (Retrieval-Augmented Generation)
- **Context Injection**: LLM responses enhanced with real-time data
- **Factual Accuracy**: Responses grounded in current market data
- **Personalization**: User-specific context for tailored advice

## Data Flow Architecture

### 1. User Query Processing
1. **Frontend**: User submits natural language query
2. **Backend API**: Receives request with user context
3. **Intent Service**: Classifies query intent using LLM
4. **Chat Orchestrator**: Routes to appropriate service based on intent
5. **Service Layer**: Executes business logic (recommendations, data fetching)
6. **RAG Integration**: Combines service results with LLM for response generation
7. **Response**: Natural language answer sent back to frontend

### 2. Real-time Data Pipeline
1. **Data Fetchers**: Continuously pull external market data
2. **Data Validation**: Ensure data quality and consistency
3. **Database Caching**: Store processed data for quick access
4. **API Serving**: Serve cached data to frontend and ML models
5. **Model Updates**: Refresh ML models with new data

### 3. Portfolio Management Flow
1. **User Actions**: Buy/sell requests through chat or trading interface
2. **Validation**: Check user balance and market conditions
3. **Execution**: Process trades through trading service
4. **Portfolio Update**: Update user holdings and transaction history
5. **Notification**: Confirm trade execution to user
6. **Analytics**: Update performance metrics and recommendations

## Security and Reliability

### 1. Authentication & Authorization
- **User Authentication**: Secure login and session management
- **API Security**: JWT tokens and request validation
- **Data Privacy**: User data encryption and access controls

### 2. Error Handling & Resilience
- **Graceful Degradation**: System continues operating with reduced functionality
- **Circuit Breakers**: Prevent cascade failures between services
- **Retry Logic**: Automatic retry for transient failures
- **Health Checks**: Continuous monitoring of service availability

### 3. Data Integrity
- **Transaction Management**: ACID compliance for financial data
- **Data Validation**: Input sanitization and output verification
- **Audit Trails**: Complete logging of all financial transactions
- **Backup & Recovery**: Regular data backups and disaster recovery

## Scalability Considerations

### 1. Horizontal Scaling
- **Load Balancing**: Distribute requests across multiple instances
- **Database Sharding**: Partition data for improved performance
- **CDN Integration**: Global content delivery for frontend assets

### 2. Performance Optimization
- **Caching Strategy**: Multi-level caching for frequently accessed data
- **Database Indexing**: Optimized queries for fast data retrieval
- **Async Processing**: Non-blocking operations for better throughput

### 3. Monitoring & Observability
- **Application Metrics**: Performance and usage analytics
- **Error Tracking**: Comprehensive error logging and alerting
- **User Analytics**: Behavior tracking for system optimization

## Technology Stack Summary

| Component | Technology | Purpose |
|-----------|------------|---------|
| Frontend | React + TypeScript + Vite | User interface |
| Backend | FastAPI + Python | API and business logic |
| Database | SQLite + SQLAlchemy | Data persistence |
| LLM | Ollama + DeepSeek-R1 | Natural language processing |
| ML | Python + scikit-learn | Predictive analytics |
| Data | yfinance + NewsAPI | External data sources |
| Deployment | Docker + Docker Compose | Container orchestration |

## Future Enhancements
- **Multi-user Support**: Enhanced user management and collaboration
- **Advanced ML Models**: Deep learning for improved predictions
- **Mobile Application**: Native mobile apps for iOS and Android
- **Real-time Streaming**: WebSocket integration for live updates
- **Third-party Integrations**: Broker API connections for direct trading
- **Advanced Analytics**: Comprehensive portfolio analytics and reporting
