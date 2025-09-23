# Technical Architecture — Financial Advisor Chatbot

## Overview
Goal:
- Provide a financial advisor chatbot in natural language.
- Capabilities:
  - Stock price predictions that translates to financial advice
  - Market trend updates
  - Latest financial news delivery

## Component: Frontend Web Interface
Responsibilities:
- Provide chatbox for user interaction.
- Display:
  - User portfolio (stock prices, holdings)
  - Latest financial news
- Forward user input to backend API.

Inputs to Backend:
- User text queries

Outputs from Backend:
- Rendered chatbot responses
- Stock Data displayed by Stock Widget
- News Data displayed by News Widget

Dependencies:
- Backend API (REST/GraphQL)

Tech Stack:
- Vite
- Tailwind
- Typescript React

## Component: Backend Server and API
Responsibilities:
- Expose APIs for frontend
- Core logic:
  - Intent classification (via LLM)
  - Route requests to ML Model or Data Fetchers based on user's intent
  - Return natural-language responses
  - Log interactions to Database

Inputs:
- User input from frontend

Outputs:
- JSON responses for frontend
- Market/news data from Data Fetchers for frontend
- Logs to Database

Dependencies:
- Database
- ML Model
- LLM Module
- External APIs
- Portfolio Manager

## Component: Database
Database:
- sqlite

Responsibilities:
- Persist application state and data:
  - Historical financial data (for ML training)
  - Real-time/cached market data
  - User queries + interaction logs
  - User's portfolio

Tables (high-level):
- `historical_prices`
- `market_cache`
- `user_logs`

Dependencies:
- Data Fetchers (populate/update)

## Component: Portfolio Manager
Responsiblities:
- Enable the user to buy/sell stocks
  - Tracks volume and price bought/sold for each stock
- Calculates current portofolio value
- Shows the monthly return

Dependencies:
- Database
- Data Fetchers

## Component: Data Fetchers
Responsibilities:
- Pull external data and refresh Database:
  - Stock prices (Yahoo Finance / yfinance)
  - Financial news (NewsAPI.org)
- Provide fresh data for ML Model + Backend API

Inputs:
- External API endpoints

Outputs:
- Normalized DB records
- JSON data to Backend

Dependencies:
- Database
- External APIs

---

## Component: Machine Learning Model (ML Model)
Type:
- Baseline: LSTM (Long Short-Term Memory) for time-series forecasting

Responsibilities:
- Predict stock price movements
- Provide prediction results to Backend

Evaluation:
- Backtesting framework for validation:
  - Run predictions on historical data
  - Evaluate trading strategies
  - Metrics: MAE, RMSE, Sharpe ratio (if strategy-based)

Inputs:
- Historical + real-time market data

Outputs:
- Prediction values (price, buy/sell/hold signals)

Dependencies:
- Database (training + inference data)
- Backtesting framework

## Component: LLM Module
Choice:
- Local open-source LLM (Ollama DeepSeek)

Responsibilities:
1. Intent Classification Phase
   - Input: raw user query
   - Output: intent label (e.g., "stock prediction", "market news")
   - Send label to Backend for routing

2. Response Generation Phase (RAG)
   - Input: backend results (predictions, news, portfolio)
   - Process:
     - Inject results into RAG prompt
     - Generate natural-language response
   - Output: coherent response string for frontend

Dependencies:
- Backend Server (for orchestration)
- Retrieved data from ML Model, Data Fetchers, Database

## Data Flow (High-Level)
1. User enters query → Frontend → Backend API
2. Backend → LLM (intent classification)
3. Backend routes to (depending on users intent):
   - ML Model (stock prediction)
   - Data Fetcher (market/news query)
4. Results returned to Backend
5. Backend builds RAG context → sends to LLM
6. LLM generates response → Backend → Frontend
7. Database updated with logs and data

