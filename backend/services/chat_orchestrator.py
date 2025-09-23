# chat_orchestrator.py - Chat orchestration service
"""
Chat orchestration service that routes user messages to appropriate services
and generates responses using LLM with context from service calls.
"""

import logging
import time
from typing import Dict, Any, Optional, List
from datetime import datetime
from pathlib import Path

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
            intent = self.intent_service.classify(message, request_id, user_context)
            logger.info(f"Intent classified: {intent.category}, user_id: {intent.user_id}")
            
            # Step 2: Validate required fields
            self._validate_required_fields(intent, user_context)
            
            # Step 3: Route to appropriate service and collect facts
            facts = self._collect_facts(intent, user_context, request_id)
            logger.info(f"Facts collected: {facts}")
            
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
                    logger.info(f"User context: {user_context}")
                    try:
                        # Call RecommenderService.stock_recommend(ticker) - mirrors /recommend/stock/{ticker}
                        recommendation = self.recommender_service.stock_recommend(ticker)
                        if recommendation:
                            # Unpack all attributes of the TradePlan/EntryPlan object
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
                            # Include key features if available
                            if hasattr(recommendation, 'features') and recommendation.features:
                                facts_parts.append(f"  Key Features: {recommendation.features}")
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
                        # Call RecommenderService.portfolio_recommend - mirrors /recommend/portfolio
                        user_ctx = self.user_service.load_user_context(user_id)
                        if user_ctx:
                            # Extract holdings dictionary from UserContext (format: {ticker: shares})
                            holdings = {ticker: position.shares for ticker, position in user_ctx.holdings.items()}
                            
                            recommendation = self.recommender_service.portfolio_recommend(
                                holdings=holdings,
                                watchlist=user_ctx.watchlist,
                                equity=user_ctx.equity,
                                user=user_ctx
                            )
                            if recommendation:
                                facts_parts.append(f"Portfolio recommendation for user {user_id}:")
                                if recommendation.get('sells'):
                                    sell_tickers = [plan.ticker for plan in recommendation['sells'] if hasattr(plan, 'ticker')]
                                    if sell_tickers:
                                        facts_parts.append(f"  Sell recommendations: {', '.join(sell_tickers)}")
                                if recommendation.get('adds'):
                                    add_tickers = [plan.ticker for plan in recommendation['adds'] if hasattr(plan, 'ticker')]
                                    if add_tickers:
                                        facts_parts.append(f"  Add to positions: {', '.join(add_tickers)}")
                                if recommendation.get('buys'):
                                    buy_tickers = [plan.ticker for plan in recommendation['buys'] if hasattr(plan, 'ticker')]
                                    if buy_tickers:
                                        facts_parts.append(f"  New buy recommendations: {', '.join(buy_tickers)}")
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
                    logger.info(f"Shortlist data: {shortlist}")
                    if shortlist and shortlist.get('stocks'):
                        facts_parts.append("Shortlist recommendations:")
                        for stock in shortlist['stocks'][:5]:  # Limit to top 5 for RAG
                            ticker = stock.get('ticker', 'Unknown')
                            sector = stock.get('sector', 'Unknown')
                            scores = stock.get('scores', {})
                            composite_score = scores.get('composite', 0)
                            facts_parts.append(f"  {ticker} ({sector}): Composite Score {composite_score:.2f}")
                    else:
                        facts_parts.append("Shortlist recommendations: No recommendations available")
                except Exception as e:
                    logger.warning(f"Error fetching shortlist: {e}")
                    facts_parts.append("Shortlist recommendations: Unable to fetch shortlist")
                
            elif intent.category == IntentCategory.FETCH_NEWS:
                raw_query = intent.query or "general market news"
                # Clean up the query for better news API results
                query = self._clean_news_query(raw_query)
                logger.info(f"Fetching news for query '{query}' (cleaned from '{raw_query}'), request_id={request_id}")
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
                            if trade_result.get('success'):
                                facts_parts.append(trade_result.get('message', f"Trade executed: {intent.trade_action} {quantity} shares of {ticker} for user {user_id}"))
                            else:
                                facts_parts.append(trade_result.get('error', f"Trade failed: Unable to execute {intent.trade_action} for {ticker}"))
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
            logger.info(f"RAG prompt: {user_prompt}")

            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ]
            
            # Generate response using LLM
            response = self.llm_client.chat(
                messages=messages,
                temperature=0.3,
                request_id=request_id,
            )
            
            # Process response to remove thinking tags
            processed_response = self._remove_thinking_tags(response)
            
            logger.info(f"Processed response: {processed_response}")
            return processed_response.strip()
            
        except LLMProviderError as e:
            logger.error(f"LLM error generating answer: {e}")
            # Fallback response
            return self._generate_fallback_answer(intent, facts)
        except Exception as e:
            logger.error(f"Error generating answer: {e}")
            return "I apologize, but I'm having trouble processing your request right now. Please try again later."
    
    def _remove_thinking_tags(self, response: str) -> str:
        """
        Remove thinking tags from LLM response.
        
        Args:
            response: Raw LLM response
            
        Returns:
            Processed response with thinking tags removed
        """
        import re
        
        # Remove <think>...</think> tags and their content
        processed = re.sub(r'<think>.*?</think>\n?', '', response, flags=re.DOTALL | re.IGNORECASE)
        
        # Remove any remaining thinking-related patterns
        processed = re.sub(r'<thinking>.*?</thinking>\n?', '', processed, flags=re.DOTALL | re.IGNORECASE)
        
        # Clean up any extra whitespace
        processed = re.sub(r'\n\s*\n', '\n', processed)
        
        return processed.strip()
    
    def _clean_news_query(self, query: str) -> str:
        """Clean news query for better API results."""
        import re
        
        if not query:
            return "financial news"
        
        query_lower = query.lower()
        
        # Handle specific patterns
        if 'financial' in query_lower:
            return 'financial news'
        elif 'market' in query_lower:
            return 'market news'
        elif 'economy' in query_lower:
            return 'economic news'
        elif 'stock' in query_lower:
            return 'stock market news'
        elif 'crypto' in query_lower or 'bitcoin' in query_lower:
            return 'cryptocurrency news'
        
        # Clean up general queries by removing question words and punctuation
        clean_query = re.sub(r'\b(what|are|the|latest|news|show|me|get|find|about)\b', '', query_lower)
        clean_query = re.sub(r'[?!.]', '', clean_query).strip()
        
        if clean_query and len(clean_query) > 3:
            return clean_query
        else:
            return 'financial news'  # Default fallback
    
    def _build_system_prompt(self, intent: IntentResult) -> str:
        """
        Build system prompt based on intent category.
        
        Args:
            intent: Classified intent
            
        Returns:
            System prompt string
        """
        # Map intent categories to prompt file names
        intent_to_file = {
            IntentCategory.STOCK_RECOMMENDATION: "stock_recommendation.txt",
            IntentCategory.PORTFOLIO_RECOMMENDATION: "portfolio_recommendation.txt",
            IntentCategory.SHORTLIST: "shortlist.txt",
            IntentCategory.FETCH_NEWS: "fetch_news.txt",
            IntentCategory.FETCH_NEWS_TICKER: "fetch_news_ticker.txt",
            IntentCategory.FETCH_STOCK_PRICE: "fetch_stock_price.txt",
            IntentCategory.USER_PORTFOLIO: "user_portfolio.txt",
            IntentCategory.USER_TRADE: "user_trade.txt",
            IntentCategory.USER_ORDER: "user_order.txt",
            IntentCategory.UNKNOWN: "unknown.txt"
        }
        
        # Get prompt file name for the intent category
        prompt_file = intent_to_file.get(intent.category, "unknown.txt")
        
        # Load prompt from file
        try:
            prompt_path = Path(__file__).parent.parent / "prompts" / prompt_file
            with open(prompt_path, 'r', encoding='utf-8') as f:
                system_prompt = f.read().strip()
            
            logger.info(f"Loaded system prompt from {prompt_file} for intent {intent.category}")
            return system_prompt
            
        except FileNotFoundError:
            logger.warning(f"Prompt file {prompt_file} not found, using fallback prompt")
            return "You are a helpful financial assistant. Provide clear, accurate, and concise responses."
        except Exception as e:
            logger.error(f"Error loading prompt file {prompt_file}: {e}")
            return "You are a helpful financial assistant. Provide clear, accurate, and concise responses."
    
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
