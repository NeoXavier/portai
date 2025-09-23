# chat_orchestrator.py - Chat orchestration service
"""
Chat orchestration service that routes user messages to appropriate services
and generates responses using LLM with context from service calls.
"""

import logging
import time
from typing import Dict, Any, Optional, List
from datetime import datetime

from ..services.intent import intent_service
from ..services.llm_client_ollama import llm_client
from ..services.recommender_service import RecommenderService
from ..services.user_service import UserService
from ..services.trading_service import TradingService
from ..data.price_adapter import PriceFetcherAdapter
from ..data.fetch import NewsAdapter
from ..models.intent import IntentCategory, IntentResult
from ..models.chat import ChatResponse
from ..core.llm_exceptions import LLMProviderError

logger = logging.getLogger(__name__)

class ChatOrchestrator:
    """
    Orchestrates chat interactions by routing intents to appropriate services
    and generating contextual responses using LLM.
    """
    
    def __init__(self):
        """Initialize ChatOrchestrator with service dependencies."""
        self.intent_service = intent_service
        self.llm_client = llm_client
        
        # Initialize service adapters
        self.recommender_service = RecommenderService()
        self.user_service = UserService()
        self.trading_service = TradingService()
        self.price_adapter = PriceFetcherAdapter()
        self.news_adapter = NewsAdapter()
        
        # Route mapping for route hints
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
        
        logger.info("ChatOrchestrator initialized successfully")
    
    def route(self, message: str, user_context: Optional[Dict[str, Any]] = None, request_id: str = None) -> ChatResponse:
        """
        Route user message through intent classification and service calls to generate response.
        
        Args:
            message: User message
            user_context: Optional user context (e.g., user_id, preferences)
            request_id: Request correlation ID for logging
            
        Returns:
            ChatResponse with answer, intent, route_hint, and facts
            
        Raises:
            ValueError: For missing required fields
            LLMProviderError: For LLM service errors
        """
        start_time = time.time()
        
        logger.info(f"Processing chat request: '{message[:50]}...', request_id={request_id}")
        
        try:
            # Step 1: Classify intent
            intent = self.intent_service.classify(message, request_id)
            logger.info(f"Intent classified: {intent.category}")
            
            # Step 2: Validate required fields
            self._validate_required_fields(intent, user_context)
            
            # Step 3: Route to appropriate service and collect facts
            facts = self._collect_facts(intent, user_context, request_id)
            
            # Step 4: Generate route hint
            route_hint = self._generate_route_hint(intent)
            
            # Step 5: Generate response using LLM
            answer = self._generate_answer(message, intent, facts, request_id)
            
            # Calculate latency
            latency_ms = int((time.time() - start_time) * 1000)
            
            # Create response
            response = ChatResponse(
                answer=answer,
                intent=intent,
                route_hint=route_hint,
                facts=facts[:500] if facts else None,  # Truncate facts to safe length
                latency_ms=latency_ms
            )
            
            logger.info(f"Chat response generated: latency={latency_ms}ms, intent={intent.category}")
            return response
            
        except Exception as e:
            latency_ms = int((time.time() - start_time) * 1000)
            logger.error(f"Chat orchestration failed: {e}, latency={latency_ms}ms")
            raise
    
    def _validate_required_fields(self, intent: IntentResult, user_context: Optional[Dict[str, Any]] = None):
        """
        Validate that required fields are present for the intent.
        
        Args:
            intent: Classified intent
            user_context: Optional user context
            
        Raises:
            ValueError: If required fields are missing
        """
        # Check for user_id requirement
        if intent.category in [IntentCategory.USER_PORTFOLIO, IntentCategory.USER_TRADE, IntentCategory.USER_ORDER]:
            if not intent.user_id and (not user_context or 'user_id' not in user_context):
                raise ValueError(f"user_id required for {intent.category}")
        
        # Check for ticker requirement
        if intent.category in [IntentCategory.STOCK_RECOMMENDATION, IntentCategory.FETCH_NEWS_TICKER, IntentCategory.FETCH_STOCK_PRICE, IntentCategory.USER_TRADE, IntentCategory.USER_ORDER]:
            if not intent.tickers:
                raise ValueError(f"ticker required for {intent.category}")
        
        # Check for trade action requirement
        if intent.category == IntentCategory.USER_TRADE:
            if not intent.trade_action:
                raise ValueError("trade_action required for USER_TRADE")
    
    def _collect_facts(self, intent: IntentResult, user_context: Optional[Dict[str, Any]], request_id: str) -> str:
        """
        Collect facts from appropriate service based on intent.
        Implements RAG (Retrieval-Augmented Generation) by calling actual services.
        
        Args:
            intent: Classified intent
            user_context: Optional user context
            request_id: Request correlation ID
            
        Returns:
            Formatted facts string with actual data
        """
        try:
            facts_parts = []
            
            if intent.category == IntentCategory.STOCK_RECOMMENDATION:
                if intent.tickers:
                    ticker = intent.tickers[0]
                    logger.info(f"Fetching stock recommendation for {ticker}, request_id={request_id}")
                    try:
                        # Call RecommenderService.stock_recommend(ticker) - mirrors /recommend/stock/{ticker}
                        recommendation = self.recommender_service.stock_recommend(ticker)
                        if recommendation:
                            facts_parts.append(f"Stock recommendation for {ticker}: {recommendation}")
                        else:
                            facts_parts.append(f"Stock recommendation for {ticker}: No specific recommendation available")
                    except Exception as e:
                        logger.warning(f"Error fetching stock recommendation for {ticker}: {e}")
                        facts_parts.append(f"Stock recommendation for {ticker}: Unable to fetch recommendation")
                    
            elif intent.category == IntentCategory.PORTFOLIO_RECOMMENDATION:
                user_id = intent.user_id or (user_context.get('user_id') if user_context else None)
                if user_id:
                    logger.info(f"Fetching portfolio recommendation for user {user_id}, request_id={request_id}")
                    try:
                        # Call RecommenderService.portfolio_recommend(user_ctx) - mirrors /recommend/portfolio
                        user_ctx = self.user_service.load_user_context(user_id)
                        if user_ctx:
                            recommendation = self.recommender_service.portfolio_recommend(user_ctx)
                            if recommendation:
                                facts_parts.append(f"Portfolio recommendation for user {user_id}: {recommendation}")
                            else:
                                facts_parts.append(f"Portfolio recommendation for user {user_id}: No specific recommendations available")
                        else:
                            facts_parts.append(f"Portfolio recommendation for user {user_id}: User context not found")
                    except Exception as e:
                        logger.warning(f"Error fetching portfolio recommendation for {user_id}: {e}")
                        facts_parts.append(f"Portfolio recommendation for user {user_id}: Unable to fetch recommendations")
                    
            elif intent.category == IntentCategory.SHORTLIST:
                logger.info(f"Fetching shortlist recommendations, request_id={request_id}")
                try:
                    # Call RecommenderService.shortlist() - mirrors /recommend/shortlist
                    shortlist = self.recommender_service.shortlist()
                    if shortlist:
                        facts_parts.append(f"Shortlist recommendations: {shortlist}")
                    else:
                        facts_parts.append("Shortlist recommendations: No recommendations available")
                except Exception as e:
                    logger.warning(f"Error fetching shortlist: {e}")
                    facts_parts.append("Shortlist recommendations: Unable to fetch shortlist")
                
            elif intent.category == IntentCategory.FETCH_NEWS:
                query = intent.query or "general market news"
                logger.info(f"Fetching news for query '{query}', request_id={request_id}")
                try:
                    # Call NewsAdapter.get_latest_news(query) - mirrors /fetch/news
                    news_items = self.news_adapter.get_latest_news(query=query, limit=5)
                    if news_items:
                        news_summaries = [f"{item.get('title', 'No title')}" for item in news_items[:3]]
                        facts_parts.append(f"Latest news about '{query}': {'; '.join(news_summaries)}")
                    else:
                        facts_parts.append(f"Latest news about '{query}': No news found")
                except Exception as e:
                    logger.warning(f"Error fetching news for query '{query}': {e}")
                    facts_parts.append(f"Latest news about '{query}': Unable to fetch news")
                
            elif intent.category == IntentCategory.FETCH_NEWS_TICKER:
                if intent.tickers:
                    ticker = intent.tickers[0]
                    logger.info(f"Fetching news for ticker {ticker}, request_id={request_id}")
                    try:
                        # Call NewsAdapter.get_company_news(ticker) - mirrors /fetch/news/{ticker}
                        news_items = self.news_adapter.get_company_news(ticker=ticker, limit=5)
                        if news_items:
                            news_summaries = [f"{item.get('title', 'No title')}" for item in news_items[:3]]
                            facts_parts.append(f"Latest news about {ticker}: {'; '.join(news_summaries)}")
                        else:
                            facts_parts.append(f"Latest news about {ticker}: No news found")
                    except Exception as e:
                        logger.warning(f"Error fetching news for ticker {ticker}: {e}")
                        facts_parts.append(f"Latest news about {ticker}: Unable to fetch news")
                    
            elif intent.category == IntentCategory.FETCH_STOCK_PRICE:
                if intent.tickers:
                    ticker = intent.tickers[0]
                    logger.info(f"Fetching stock price for {ticker}, request_id={request_id}")
                    try:
                        # Call PriceFetcherAdapter.load_single_df(ticker) - mirrors /fetch/price/{ticker}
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
                        else:
                            facts_parts.append(f"Stock price for {ticker}: No price data available")
                    except Exception as e:
                        logger.warning(f"Error fetching stock price for {ticker}: {e}")
                        facts_parts.append(f"Stock price for {ticker}: Unable to fetch price data")
                    
            elif intent.category == IntentCategory.USER_PORTFOLIO:
                user_id = intent.user_id or (user_context.get('user_id') if user_context else None)
                if user_id:
                    logger.info(f"Fetching portfolio for user {user_id}, request_id={request_id}")
                    try:
                        # Call UserService.get_portfolio_summary(user_id) - mirrors /{user_id}/portfolio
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
                        else:
                            facts_parts.append(f"Portfolio for user {user_id}: User not found")
                    except Exception as e:
                        logger.warning(f"Error fetching portfolio for user {user_id}: {e}")
                        facts_parts.append(f"Portfolio for user {user_id}: Unable to fetch portfolio")
                    
            elif intent.category == IntentCategory.USER_TRADE:
                if intent.tickers and intent.trade_action:
                    ticker = intent.tickers[0]
                    user_id = intent.user_id or (user_context.get('user_id') if user_context else None)
                    if user_id:
                        logger.info(f"Executing trade {intent.trade_action} {ticker} for user {user_id}, request_id={request_id}")
                        try:
                            # Call TradeService.execute_trade(user_id, action, ticker, qty, price) - mirrors /{user_id}/trade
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
                        except Exception as e:
                            logger.warning(f"Error executing trade for {ticker}: {e}")
                            facts_parts.append(f"Trade error: Unable to execute {intent.trade_action} for {ticker}")
                    else:
                        facts_parts.append(f"Trade {intent.trade_action} for {ticker}: User ID required")
                    
            elif intent.category == IntentCategory.USER_ORDER:
                if intent.tickers and intent.trade_action:
                    ticker = intent.tickers[0]
                    user_id = intent.user_id or (user_context.get('user_id') if user_context else None)
                    quantity = intent.quantity
                    price = intent.price
                    
                    if user_id and quantity and price:
                        logger.info(f"Placing order {intent.trade_action} {quantity} {ticker} @ ${price} for user {user_id}, request_id={request_id}")
                        try:
                            # Call OrdersService.place_order(user_id, ticker, side, qty, price) - mirrors /{user_id}/orders
                            # Note: Assuming trading_service has a place_order method, otherwise use execute_trade
                            order_result = self.trading_service.execute_trade(
                                user_id=user_id,
                                action=intent.trade_action,
                                ticker=ticker,
                                quantity=quantity,
                                price=price
                            )
                            if order_result:
                                facts_parts.append(f"Order placed: {intent.trade_action} {quantity} shares of {ticker} at ${price} for user {user_id}")
                            else:
                                facts_parts.append(f"Order failed: Unable to place {intent.trade_action} order for {ticker}")
                        except Exception as e:
                            logger.warning(f"Error placing order for {ticker}: {e}")
                            facts_parts.append(f"Order error: Unable to place {intent.trade_action} order for {ticker}")
                    else:
                        missing = []
                        if not user_id: missing.append("user_id")
                        if not quantity: missing.append("quantity")
                        if not price: missing.append("price")
                        facts_parts.append(f"Order {intent.trade_action} for {ticker}: Missing required fields: {', '.join(missing)}")
            
            return " | ".join(facts_parts) if facts_parts else "No specific facts available"
            
        except Exception as e:
            logger.warning(f"Error collecting facts: {e}")
            return "Facts collection failed"
    
    def _generate_route_hint(self, intent: IntentResult) -> str:
        """
        Generate route hint based on intent.
        
        Args:
            intent: Classified intent
            
        Returns:
            Route hint string
        """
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
    
    def _generate_answer(self, message: str, intent: IntentResult, facts: str, request_id: str) -> str:
        """
        Generate answer using LLM with context from service calls.
        
        Args:
            message: Original user message
            intent: Classified intent
            facts: Facts from service calls
            request_id: Request correlation ID
            
        Returns:
            Generated answer string
        """
        try:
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
            
        except LLMProviderError as e:
            logger.error(f"LLM error generating answer: {e}")
            # Fallback response
            return self._generate_fallback_answer(intent, facts)
        except Exception as e:
            logger.error(f"Error generating answer: {e}")
            return "I apologize, but I'm having trouble processing your request right now. Please try again later."
    
    def _build_system_prompt(self, intent: IntentResult) -> str:
        """
        Build system prompt based on intent category.
        
        Args:
            intent: Classified intent
            
        Returns:
            System prompt string
        """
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
    
    def _generate_fallback_answer(self, intent: IntentResult, facts: str) -> str:
        """
        Generate fallback answer when LLM is unavailable.
        
        Args:
            intent: Classified intent
            facts: Facts from service calls
            
        Returns:
            Fallback answer string
        """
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

# Global instance
chat_orchestrator = ChatOrchestrator()
