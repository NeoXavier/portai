# Chat Orchestrator System

This document describes the chat orchestration system that coordinates intent classification, service calls, and response generation using LLM with context from backend services.

## Overview

The Chat Orchestrator implements a Retrieval-Augmented Generation (RAG) pattern where:
1. **Intent Classification**: Determines what the user wants
2. **Service Calls**: Retrieves relevant facts from backend services
3. **Context Building**: Formats facts for LLM consumption
4. **Response Generation**: Uses LLM to generate contextual responses

This approach ensures responses are grounded in real data while maintaining conversational quality.

## Architecture

### Core Components

```python
class ChatOrchestrator:
    def __init__(self):
        self.intent_service = intent_service
        self.llm_client = llm_client
        
        # Service adapters
        self.recommender_service = RecommenderService()
        self.user_service = UserService()
        self.trading_service = TradingService()
        self.price_adapter = PriceFetcherAdapter()
        self.news_adapter = NewsAdapter()
        
        # Route mapping for API hints
        self.route_mapping = {
            IntentCategory.STOCK_RECOMMENDATION: "/recommend/stock/{ticker}",
            IntentCategory.PORTFOLIO_RECOMMENDATION: "/recommend/portfolio",
            IntentCategory.SHORTLIST: "/recommend/shortlist",
            IntentCategory.FETCH_NEWS: "/fetch/news",
            IntentCategory.FETCH_NEWS_TICKER: "/fetch/news/{ticker}",
            IntentCategory.FETCH_STOCK_PRICE: "/fetch/price/{ticker}",
            IntentCategory.USER_PORTFOLIO: "/{user_id}/portfolio",
            IntentCategory.USER_TRADE: "/{user_id}/trade",
            IntentCategory.USER_ORDER: "/{user_id}/orders"
        }
```

### Service Dependencies

| Service | Purpose | Data Source |
|---------|---------|-------------|
| `IntentService` | Classify user queries | LLM + Regex fallback |
| `RecommenderService` | Stock/portfolio recommendations | ML models + market data |
| `UserService` | User profiles and context | Database |
| `TradingService` | Trade execution | Database + market data |
| `PriceAdapter` | Stock price data | yfinance API |
| `NewsAdapter` | Financial news | External news APIs |

## Orchestration Flow

### 1. Request Processing

```python
def route(self, message: str, user_context: Optional[Dict[str, Any]] = None, request_id: str = None) -> ChatResponse:
    start_time = time.time()
    
    # Step 1: Classify intent
    intent = self.intent_service.classify(message, request_id, user_context)
    
    # Step 2: Validate required fields
    self._validate_required_fields(intent, user_context)
    
    # Step 3: Collect facts from services
    facts = self._collect_facts(intent, user_context, request_id)
    
    # Step 4: Generate route hint
    route_hint = self._generate_route_hint(intent)
    
    # Step 5: Generate response using LLM
    answer = self._generate_answer(message, intent, facts, request_id)
    
    # Step 6: Create response
    latency_ms = int((time.time() - start_time) * 1000)
    return ChatResponse(
        answer=answer,
        intent=intent,
        route_hint=route_hint,
        facts=facts[:500] if facts else None,  # Truncate for safety
        latency_ms=latency_ms
    )
```

### 2. Intent Validation

The orchestrator validates that required fields are present for each intent category:

```python
def _validate_required_fields(self, intent: IntentResult, user_context: Optional[Dict[str, Any]] = None):
    # User ID requirements
    if intent.category in [IntentCategory.USER_PORTFOLIO, IntentCategory.USER_TRADE, IntentCategory.USER_ORDER]:
        if not intent.user_id and (not user_context or 'user_id' not in user_context):
            raise ValueError(f"user_id required for {intent.category}")
    
    # Ticker requirements
    if intent.category in [IntentCategory.STOCK_RECOMMENDATION, IntentCategory.FETCH_NEWS_TICKER, 
                          IntentCategory.FETCH_STOCK_PRICE, IntentCategory.USER_TRADE, IntentCategory.USER_ORDER]:
        if not intent.tickers:
            raise ValueError(f"ticker required for {intent.category}")
    
    # Trade action requirements
    if intent.category == IntentCategory.USER_TRADE:
        if not intent.trade_action:
            raise ValueError("trade_action required for USER_TRADE")
```

## Facts Collection (RAG Implementation)

The orchestrator implements RAG by calling actual backend services and formatting their responses as structured facts for the LLM.

### Stock Recommendation Facts

```python
if intent.category == IntentCategory.STOCK_RECOMMENDATION:
    if intent.tickers:
        ticker = intent.tickers[0]
        recommendation = self.recommender_service.stock_recommend(ticker)
        if recommendation:
            # Unpack TradePlan/EntryPlan object attributes
            facts_parts.append(f"Stock recommendation for {ticker}:")
            facts_parts.append(f"  Action: {recommendation.action}")
            facts_parts.append(f"  Side: {recommendation.side}")
            facts_parts.append(f"  Shares: {recommendation.shares}")
            facts_parts.append(f"  Entry Price: ${recommendation.entry:.2f}" if recommendation.entry else "  Entry Price: Not specified")
            facts_parts.append(f"  Take Profit: ${recommendation.tp:.2f}" if recommendation.tp else "  Take Profit: Not specified")
            facts_parts.append(f"  Stop Loss: ${recommendation.sl:.2f}" if recommendation.sl else "  Stop Loss: Not specified")
            facts_parts.append(f"  Reason: {recommendation.reason}")
            if recommendation.meta_proba:
                facts_parts.append(f"  Confidence: {recommendation.meta_proba:.2%}")
            if recommendation.notes:
                facts_parts.append(f"  Notes: {recommendation.notes}")
```

**Example Output**:
```
Stock recommendation for NVDA: Action: BUY, Side: LONG, Shares: 10, Entry Price: $420.00, Take Profit: $500.00, Stop Loss: $380.00, Reason: Strong momentum and quality scores, Confidence: 85%, Notes: Consider for growth portfolio
```

### Portfolio Recommendation Facts

```python
elif intent.category == IntentCategory.PORTFOLIO_RECOMMENDATION:
    user_id = intent.user_id or (user_context.get('user_id') if user_context else None)
    if user_id:
        user_ctx = self.user_service.load_user_context(user_id)
        if user_ctx:
            recommendation = self.recommender_service.portfolio_recommend(user_ctx)
            if recommendation:
                facts_parts.append(f"Portfolio recommendation for user {user_id}:")
                if recommendation.get('sells'):
                    facts_parts.append(f"  Sell recommendations: {', '.join(recommendation['sells'])}")
                if recommendation.get('adds'):
                    facts_parts.append(f"  Add to positions: {', '.join(recommendation['adds'])}")
                if recommendation.get('buys'):
                    facts_parts.append(f"  New buy recommendations: {', '.join(recommendation['buys'])}")
```

**Example Output**:
```
Portfolio recommendation for user u123: Sell recommendations: TSLA, Add to positions: GOOGL, New buy recommendations: NVDA, MSFT
```

### Shortlist Facts

```python
elif intent.category == IntentCategory.SHORTLIST:
    shortlist = self.recommender_service.shortlist()
    if shortlist and shortlist.get('stocks'):
        facts_parts.append("Shortlist recommendations:")
        for stock in shortlist['stocks'][:5]:  # Limit to top 5 for RAG
            ticker = stock.get('ticker', 'Unknown')
            sector = stock.get('sector', 'Unknown')
            scores = stock.get('scores', {})
            composite_score = scores.get('composite', 0)
            facts_parts.append(f"  {ticker} ({sector}): Composite Score {composite_score:.2f}")
```

**Example Output**:
```
Shortlist recommendations: NVDA (Technology): Composite Score 8.20, GOOGL (Technology): Composite Score 7.90, MSFT (Technology): Composite Score 7.50
```

### News Facts

```python
elif intent.category == IntentCategory.FETCH_NEWS:
    query = intent.query or "general market news"
    news_items = self.news_adapter.get_latest_news(query=query, limit=5)
    if news_items:
        news_summaries = [f"{item.get('title', 'No title')}" for item in news_items[:3]]
        facts_parts.append(f"Latest news about '{query}': {'; '.join(news_summaries)}")
```

**Example Output**:
```
Latest news about 'inflation': Federal Reserve inflation monitoring; Updated CPI data; Market reactions to monetary policy
```

### Stock Price Facts

```python
elif intent.category == IntentCategory.FETCH_STOCK_PRICE:
    if intent.tickers:
        ticker = intent.tickers[0]
        df = self.price_adapter.load_single_df(ticker)
        if not df.empty:
            latest = df.iloc[-1]
            current_price = latest.get('close', 'N/A')
            change = latest.get('change', 0) if 'change' in latest else 0
            change_percent = latest.get('change_percent', 0) if 'change_percent' in latest else 0
            volume = latest.get('volume', 'N/A')
            
            price_info = f"Current price: ${current_price}"
            if change != 0:
                price_info += f", Change: {change:+.2f} ({change_percent:+.2f}%)"
            if volume != 'N/A':
                price_info += f", Volume: {volume:,}"
                
            facts_parts.append(f"Stock price for {ticker}: {price_info}")
```

**Example Output**:
```
Stock price for AAPL: Current price: $155.00, Change: +2.50 (1.64%), Volume: 50,000,000
```

### Portfolio Facts

```python
elif intent.category == IntentCategory.USER_PORTFOLIO:
    user_id = intent.user_id or (user_context.get('user_id') if user_context else None)
    if user_id:
        user_ctx = self.user_service.load_user_context(user_id)
        if user_ctx:
            portfolio_info = f"Total equity: ${user_ctx.equity:,.2f}"
            portfolio_info += f", Positions: {len(user_ctx.holdings)}"
            if user_ctx.holdings:
                holdings_summary = []
                for ticker, position in list(user_ctx.holdings.items())[:3]:  # Show top 3
                    holdings_summary.append(f"{ticker}: {position.shares} shares @ ${position.current_price:.2f}")
                portfolio_info += f", Top holdings: {'; '.join(holdings_summary)}"
            facts_parts.append(f"Portfolio for user {user_id}: {portfolio_info}")
```

**Example Output**:
```
Portfolio for user u123: Total equity: $100,000.00, Positions: 2, Top holdings: AAPL: 100 shares @ $155.00; TSLA: 50 shares @ $190.00
```

### Trade Execution Facts

```python
elif intent.category == IntentCategory.USER_TRADE:
    if intent.tickers and intent.trade_action:
        ticker = intent.tickers[0]
        user_id = intent.user_id or (user_context.get('user_id') if user_context else None)
        if user_id:
            quantity = intent.quantity or 1  # Default to 1 share if not specified
            trade_result = self.trading_service.execute_trade(
                user_id=user_id,
                action=intent.trade_action,
                ticker=ticker,
                quantity=quantity
            )
            if trade_result:
                facts_parts.append(f"Trade executed: {intent.trade_action} {quantity} shares of {ticker} for user {user_id}")
            else:
                facts_parts.append(f"Trade failed: Unable to execute {intent.trade_action} for {ticker}")
```

**Example Output**:
```
Trade executed: BUY 10 shares of NVDA for user u123
```

## Response Generation

### System Prompt Building

The orchestrator builds context-specific system prompts based on intent:

```python
def _build_system_prompt(self, intent: IntentResult) -> str:
    base_prompt = "You are a helpful financial assistant. Provide clear, accurate, and concise responses."
    
    intent_prompts = {
        IntentCategory.STOCK_RECOMMENDATION: "Focus on stock analysis and investment recommendations. Be objective about risks.",
        IntentCategory.PORTFOLIO_RECOMMENDATION: "Provide balanced portfolio advice considering diversification and risk management.",
        IntentCategory.SHORTLIST: "Present a curated list of investment opportunities with brief explanations.",
        IntentCategory.FETCH_NEWS: "Summarize relevant financial news in a clear, unbiased manner.",
        IntentCategory.FETCH_NEWS_TICKER: "Provide company-specific news and analysis relevant to the stock mentioned.",
        IntentCategory.FETCH_STOCK_PRICE: "Give current price information and relevant market context.",
        IntentCategory.USER_PORTFOLIO: "Analyze the user's portfolio and provide insights on performance and allocation.",
        IntentCategory.USER_TRADE: "Provide guidance on the requested trade, including risks and considerations.",
        IntentCategory.USER_ORDER: "Explain the order details and any important considerations for execution.",
        IntentCategory.UNKNOWN: "Provide helpful information or ask for clarification about the user's request."
    }
    
    intent_prompt = intent_prompts.get(intent.category, "")
    return f"{base_prompt} {intent_prompt}".strip()
```

### LLM Request Format

```python
def _generate_answer(self, message: str, intent: IntentResult, facts: str, request_id: str) -> str:
    # Build system prompt based on intent
    system_prompt = self._build_system_prompt(intent)
    
    # Build user prompt with context
    user_prompt = f"User: {message}\n\nContext: {facts}"
    
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt}
    ]
    
    # Generate response using LLM
    response = self.llm_client.chat(
        messages=messages,
        temperature=0.3,
        max_tokens=300,
        request_id=request_id
    )
    
    return response.strip()
```

### Example Request/Response Flow

#### Input
```
User: "Recommend NVDA stock"
```

#### Facts Collected
```
Stock recommendation for NVDA: Action: BUY, Side: LONG, Shares: 10, Entry Price: $420.00, Take Profit: $500.00, Stop Loss: $380.00, Reason: Strong momentum and quality scores, Confidence: 85%, Notes: Consider for growth portfolio
```

#### System Prompt
```
You are a helpful financial assistant. Provide clear, accurate, and concise responses. Focus on stock analysis and investment recommendations. Be objective about risks.
```

#### User Prompt
```
User: Recommend NVDA stock

Context: Stock recommendation for NVDA: Action: BUY, Side: LONG, Shares: 10, Entry Price: $420.00, Take Profit: $500.00, Stop Loss: $380.00, Reason: Strong momentum and quality scores, Confidence: 85%, Notes: Consider for growth portfolio
```

#### LLM Response
```
Based on our analysis, I recommend NVDA as a BUY with the following details:

**Recommendation**: BUY NVDA
**Entry Price**: $420.00
**Position Size**: 10 shares
**Take Profit**: $500.00 (+19% upside)
**Stop Loss**: $380.00 (-9.5% downside)

**Rationale**: The stock shows strong momentum and quality scores with an 85% confidence level. This recommendation is suitable for a growth-focused portfolio.

**Risk Considerations**: Set your stop loss at $380 to limit downside risk. Monitor for any changes in the momentum indicators that could affect the recommendation.
```

## Route Hint Generation

The orchestrator generates route hints to help clients understand which API endpoint would handle the request:

```python
def _generate_route_hint(self, intent: IntentResult) -> str:
    if intent.category == IntentCategory.UNKNOWN:
        return "/unknown"
    
    route_template = self.route_mapping.get(intent.category, "/unknown")
    
    # Replace placeholders
    if "{ticker}" in route_template and intent.tickers:
        route_hint = route_template.format(ticker=intent.tickers[0])
    elif "{user_id}" in route_template and intent.user_id:
        route_hint = route_template.format(user_id=intent.user_id)
    else:
        route_hint = route_template
    
    return route_hint
```

### Route Hint Examples

| Intent | Route Hint |
|--------|------------|
| `STOCK_RECOMMENDATION` with `["NVDA"]` | `/recommend/stock/NVDA` |
| `PORTFOLIO_RECOMMENDATION` | `/recommend/portfolio` |
| `SHORTLIST` | `/recommend/shortlist` |
| `FETCH_NEWS_TICKER` with `["AAPL"]` | `/fetch/news/AAPL` |
| `FETCH_STOCK_PRICE` with `["TSLA"]` | `/fetch/price/TSLA` |
| `USER_PORTFOLIO` with `user_id="u123"` | `/u123/portfolio` |
| `USER_TRADE` with `user_id="u123"` | `/u123/trade` |
| `USER_ORDER` with `user_id="u123"` | `/u123/orders` |

## Error Handling and Fallbacks

### Service Call Failures

```python
try:
    recommendation = self.recommender_service.stock_recommend(ticker)
    if recommendation:
        # Process recommendation
        facts_parts.append(f"Stock recommendation for {ticker}: ...")
    else:
        facts_parts.append(f"Stock recommendation for {ticker}: No specific recommendation available")
except Exception as e:
    logger.warning(f"Error fetching stock recommendation for {ticker}: {e}")
    facts_parts.append(f"Stock recommendation for {ticker}: Unable to fetch recommendation")
```

### LLM Generation Failures

```python
try:
    response = self.llm_client.chat(messages=messages, temperature=0.3, max_tokens=300, request_id=request_id)
    return response.strip()
except LLMProviderError as e:
    logger.error(f"LLM error generating answer: {e}")
    # Fallback response
    return self._generate_fallback_answer(intent, facts)
except Exception as e:
    logger.error(f"Error generating answer: {e}")
    return "I apologize, but I'm having trouble processing your request right now. Please try again later."
```

### Fallback Response Generation

```python
def _generate_fallback_answer(self, intent: IntentResult, facts: str) -> str:
    if intent.category == IntentCategory.STOCK_RECOMMENDATION:
        return f"I understand you're asking about stock recommendations. {facts}"
    elif intent.category == IntentCategory.PORTFOLIO_RECOMMENDATION:
        return f"I can help with portfolio recommendations. {facts}"
    elif intent.category == IntentCategory.SHORTLIST:
        return f"I can provide you with a curated shortlist of stocks. {facts}"
    elif intent.category in [IntentCategory.FETCH_NEWS, IntentCategory.FETCH_NEWS_TICKER]:
        return f"I can help you find relevant news. {facts}"
    elif intent.category == IntentCategory.FETCH_STOCK_PRICE:
        return f"I can provide current stock price information. {facts}"
    elif intent.category == IntentCategory.USER_PORTFOLIO:
        return f"I can show you your portfolio information. {facts}"
    elif intent.category in [IntentCategory.USER_TRADE, IntentCategory.USER_ORDER]:
        return f"I can help you with trading operations. {facts}"
    else:
        return f"I'm here to help with your financial questions. {facts}"
```

## Performance Considerations

### Fact Truncation
```python
facts=facts[:500] if facts else None,  # Truncate facts to safe length
```

### Service Timeout Handling
- Each service call has individual error handling
- Failed service calls don't block the entire response
- Partial facts are still provided to the LLM

### Memory Management
- Facts are limited to 500 characters to prevent token overflow
- Service responses are processed immediately without caching
- Large data structures are not stored in memory

### Latency Tracking
```python
start_time = time.time()
# ... processing ...
latency_ms = int((time.time() - start_time) * 1000)
```

## Monitoring and Logging

### Request Logging
```python
logger.info(f"Processing chat request: '{message[:50]}...', request_id={request_id}")
logger.info(f"Intent classified: {intent.category}, user_id: {intent.user_id}")
logger.info(f"Chat response generated: latency={latency_ms}ms, intent={intent.category}")
```

### Error Logging
```python
logger.warning(f"Error fetching stock recommendation for {ticker}: {e}")
logger.error(f"LLM error generating answer: {e}")
```

### Performance Metrics
- Request latency tracking
- Intent classification success rate
- Service call success rates
- LLM generation success rate

## Testing

### Unit Tests
```python
def test_stock_recommendation_orchestration():
    orchestrator = ChatOrchestrator()
    response = orchestrator.route("Recommend NVDA stock")
    
    assert response.intent.category == IntentCategory.STOCK_RECOMMENDATION
    assert "NVDA" in response.intent.tickers
    assert response.route_hint == "/recommend/stock/NVDA"
    assert "NVDA" in response.facts
    assert response.latency_ms > 0
```

### Integration Tests
```python
def test_end_to_end_orchestration():
    orchestrator = ChatOrchestrator()
    user_context = {"user_id": "test_user"}
    response = orchestrator.route("Show my portfolio", user_context=user_context)
    
    assert response.intent.category == IntentCategory.USER_PORTFOLIO
    assert response.intent.user_id == "test_user"
    assert "portfolio" in response.facts.lower()
    assert response.answer is not None
```

### Mock Testing
```python
def test_orchestration_with_mock_services():
    # Mock services to return predictable data
    with patch('orchestrator.recommender_service') as mock_recommender:
        mock_recommender.stock_recommend.return_value = MockTradePlan()
        
        orchestrator = ChatOrchestrator()
        response = orchestrator.route("Recommend AAPL")
        
        assert response.facts is not None
        assert "AAPL" in response.facts
```

This orchestration system provides a robust, scalable foundation for conversational AI with real-time data integration and comprehensive error handling.
