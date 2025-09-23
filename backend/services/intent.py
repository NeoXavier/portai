# intent.py - Intent classification service
"""
Intent classification service using OllamaClient for user query categorization.
"""

import re
import json
import logging
from typing import Dict, Any, Optional
from pathlib import Path

from ..services.llm_client_ollama import llm_client
from ..models.intent import IntentResult, IntentCategory, TradeAction
from ..core.llm_exceptions import LLMProviderError, ClassificationFormatError

logger = logging.getLogger(__name__)

class IntentService:
    """
    Service for classifying user queries into specific intent categories.
    
    Uses OllamaClient for LLM-based classification with regex fallback.
    """
    
    def __init__(self, prompt_file: str = None):
        """
        Initialize IntentService.
        
        Args:
            prompt_file: Path to prompt file (defaults to backend/prompts/intent_ollama.txt)
        """
        if prompt_file is None:
            # Default to backend/prompts/intent_ollama.txt
            current_dir = Path(__file__).parent
            prompt_file = str(current_dir.parent / "prompts" / "intent_ollama.txt")
        
        self.prompt_file = prompt_file
        self.system_prompt = self._load_prompt()
        
        # Regex patterns for fallback classification
        self.ticker_pattern = re.compile(r'\b([A-Z]{2,5}(?:[.-][A-Z]{1,2})?)\b')
        
        # Keyword mappings for fallback
        self.keyword_mappings = {
            'SHORTLIST': ['shortlist', 'top picks', 'watchlist', 'curated', 'best stocks'],
            'USER_PORTFOLIO': ['portfolio', 'holdings', 'positions', 'my stocks', 'my investments'],
            'FETCH_STOCK_PRICE': ['price', 'quote', 'current', 'trading at', 'cost'],
            'FETCH_NEWS_TICKER': ['news on', 'news about', 'latest on', 'update on'],
            'FETCH_NEWS': ['news', 'market news', 'financial news', 'updates'],
            'USER_TRADE': ['buy', 'sell', 'close', 'purchase', 'liquidate'],
            'USER_ORDER': ['order', 'limit', 'at $', 'place order', 'limit order'],
            'STOCK_RECOMMENDATION': ['recommend', 'should i buy', 'analysis', 'opinion on'],
            'PORTFOLIO_RECOMMENDATION': ['what should i buy', 'portfolio advice', 'investment advice']
        }
        
        logger.info(f"IntentService initialized with prompt file: {prompt_file}")
    
    def _load_prompt(self) -> str:
        """Load the classification prompt from file."""
        try:
            with open(self.prompt_file, 'r', encoding='utf-8') as f:
                return f.read().strip()
        except FileNotFoundError:
            logger.warning(f"Prompt file not found: {self.prompt_file}, using default prompt")
            return self._get_default_prompt()
        except Exception as e:
            logger.error(f"Error loading prompt file: {e}, using default prompt")
            return self._get_default_prompt()
    
    def _get_default_prompt(self) -> str:
        """Get default prompt if file loading fails."""
        return """You are a financial assistant that classifies user queries.

Classify the user message into one of these categories:
- STOCK_RECOMMENDATION: Questions about specific stock recommendations
- PORTFOLIO_RECOMMENDATION: Questions about overall portfolio recommendations
- SHORTLIST: Requests for watchlists or top picks
- FETCH_NEWS: General news requests
- FETCH_NEWS_TICKER: News requests about specific companies
- FETCH_STOCK_PRICE: Requests for current stock prices
- USER_PORTFOLIO: Requests to view user's portfolio
- USER_TRADE: Requests to execute trades
- USER_ORDER: Requests to place orders with specific prices
- UNKNOWN: Any other query

Respond with ONLY a valid JSON object: {"category": "CATEGORY_NAME", "tickers": ["TICKER1"], "user_id": "user123", "query": "search term", "trade_action": "BUY", "quantity": 100, "price": 210.50}"""
    
    def classify(self, message: str, request_id: str = None, user_context: Optional[Dict[str, Any]] = None) -> IntentResult:
        """
        Classify user message into intent category with extracted fields.
        
        Args:
            message: User message to classify
            request_id: Request correlation ID for logging
            user_context: Optional user context (e.g., user_id, preferences)
            
        Returns:
            IntentResult with category and extracted fields
            
        Raises:
            ClassificationFormatError: If classification fails completely
        """
        if not message or not isinstance(message, str):
            logger.warning("Empty or invalid message provided, returning UNKNOWN")
            return IntentResult(category=IntentCategory.UNKNOWN)
        
        logger.info(f"Classifying message: '{message[:50]}...', request_id={request_id}")
        
        try:
            # Try LLM-based classification first
            result = self._classify_with_llm(message, request_id, user_context)
            if result:
                logger.info(f"LLM classification successful: {result.category}")
                return result
        except Exception as e:
            logger.warning(f"LLM classification failed: {e}, falling back to regex")
        
        # Fallback to regex-based classification
        try:
            result = self._classify_with_regex(message, user_context)
            logger.info(f"Regex fallback classification: {result.category}")
            return result
        except Exception as e:
            logger.error(f"Regex classification failed: {e}")
            return IntentResult(category=IntentCategory.UNKNOWN)
    
    def _classify_with_llm(self, message: str, request_id: str = None, user_context: Optional[Dict[str, Any]] = None) -> Optional[IntentResult]:
        """
        Classify message using OllamaClient.
        
        Args:
            message: User message
            request_id: Request correlation ID
            user_context: Optional user context (e.g., user_id, preferences)
            
        Returns:
            IntentResult or None if classification fails
        """
        messages = [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": message}
        ]
        
        try:
            # Get classification response with low temperature for consistency
            response_text = llm_client.chat(
                messages=messages,
                temperature=0.1,
                request_id=request_id
            )
            
            logger.debug(f"LLM classification response: {response_text}")
            
            # Parse JSON response
            classification_data = self._parse_json_response(response_text)
            
            # Validate and create IntentResult
            result = self._create_intent_result(classification_data)
            
            # If user_id wasn't extracted from LLM response but is available in context, use it
            if not result.user_id and user_context and user_context.get('user_id'):
                result.user_id = user_context.get('user_id')
                logger.info(f"Using user_id from context: {result.user_id}")
            
            return result
            
        except Exception as e:
            logger.error(f"LLM classification error: {e}")
            raise
    
    def _parse_json_response(self, response_text: str) -> Dict[str, Any]:
        """
        Parse JSON from LLM response, handling various formats.
        
        Args:
            response_text: Raw LLM response
            
        Returns:
            Parsed classification data
            
        Raises:
            ClassificationFormatError: If JSON parsing fails
        """
        # Clean up response text
        response_text = response_text.strip()
        
        # Remove <think> tags if present
        response_text = re.sub(r'<think>.*?</think>', '', response_text, flags=re.DOTALL)
        response_text = re.sub(r'<think>.*$', '', response_text, flags=re.DOTALL)
        response_text = response_text.strip()
        
        # Try to find JSON object
        json_match = re.search(r'\{[^}]*\}', response_text)
        if json_match:
            json_text = json_match.group(0)
        else:
            # Fallback: find first { and last }
            start_idx = response_text.find('{')
            end_idx = response_text.rfind('}')
            
            if start_idx == -1 or end_idx == -1 or start_idx >= end_idx:
                raise ClassificationFormatError("No valid JSON object found in response")
            
            json_text = response_text[start_idx:end_idx + 1]
        
        try:
            return json.loads(json_text)
        except json.JSONDecodeError as e:
            raise ClassificationFormatError(f"Invalid JSON in response: {str(e)}")
    
    def _create_intent_result(self, data: Dict[str, Any]) -> IntentResult:
        """
        Create IntentResult from parsed classification data.
        
        Args:
            data: Parsed classification data
            
        Returns:
            IntentResult object
        """
        # Validate category
        category_str = data.get('category', 'UNKNOWN')
        try:
            category = IntentCategory(category_str)
        except ValueError:
            logger.warning(f"Invalid category '{category_str}', defaulting to UNKNOWN")
            category = IntentCategory.UNKNOWN
        
        # Extract and validate fields
        tickers = data.get('tickers', [])
        if not isinstance(tickers, list):
            tickers = []
        
        # Clean and validate tickers
        clean_tickers = []
        for ticker in tickers:
            if isinstance(ticker, str) and ticker.strip():
                clean_ticker = ticker.strip().upper()
                if re.match(r'^[A-Z]{1,5}(?:[.-][A-Z]{1,2})?$', clean_ticker):
                    clean_tickers.append(clean_ticker)
        
        # Limit to 5 tickers
        clean_tickers = clean_tickers[:5]
        
        # Extract other fields
        user_id = data.get('user_id')
        if user_id and not isinstance(user_id, str):
            user_id = str(user_id)
        
        query = data.get('query')
        if query and not isinstance(query, str):
            query = str(query)
        
        trade_action = data.get('trade_action')
        if trade_action:
            try:
                trade_action = TradeAction(trade_action.upper())
            except ValueError:
                trade_action = None
        
        quantity = data.get('quantity')
        if quantity is not None:
            try:
                quantity = int(quantity)
                if quantity < 1:
                    quantity = None
            except (ValueError, TypeError):
                quantity = None
        
        price = data.get('price')
        if price is not None:
            try:
                price = float(price)
                if price < 0:
                    price = None
            except (ValueError, TypeError):
                price = None
        
        return IntentResult(
            category=category,
            tickers=clean_tickers,
            user_id=user_id,
            query=query,
            trade_action=trade_action,
            quantity=quantity,
            price=price
        )
    
    def _classify_with_regex(self, message: str, user_context: Optional[Dict[str, Any]] = None) -> IntentResult:
        """
        Fallback classification using regex patterns and keyword matching.
        
        Args:
            message: User message
            
        Returns:
            IntentResult from regex classification
        """
        message_lower = message.lower()
        
        # Extract tickers (more precise pattern)
        tickers = []
        # Look for common ticker patterns in context
        ticker_context_patterns = [
            r'\b([A-Z]{2,5})\s+(?:stock|shares?|price|quote)',
            r'(?:buy|sell|hold|trade|invest)\s+([A-Z]{2,5})',
            r'([A-Z]{2,5})\s+(?:is|at|trading)',
            r'news\s+(?:on|about)\s+([A-Z]{2,5})',
            r'recommend\s+([A-Z]{2,5})'
        ]
        
        for pattern in ticker_context_patterns:
            matches = re.findall(pattern, message, re.IGNORECASE)
            tickers.extend(matches)
        
        # Also look for standalone tickers (2-5 uppercase letters)
        standalone_tickers = re.findall(r'\b([A-Z]{2,5})\b', message.upper())
        tickers.extend(standalone_tickers)
        
        # Filter and clean tickers
        clean_tickers = []
        for ticker in tickers:
            ticker = ticker.upper().strip()
            # Must be 2-5 letters, not common words
            if (len(ticker) >= 2 and len(ticker) <= 5 and 
                ticker not in ['THE', 'AND', 'FOR', 'YOU', 'ARE', 'NOT', 'BUT', 'HIS', 'HER', 'ALL', 'CAN', 'HAD', 'WAS', 'ONE', 'OUR', 'OUT', 'DAY', 'GET', 'HAS', 'HIM', 'HIS', 'HOW', 'ITS', 'MAY', 'NEW', 'NOW', 'OLD', 'SEE', 'TWO', 'WAY', 'WHO', 'BOY', 'DID', 'MAN', 'MEN', 'PUT', 'SAY', 'SHE', 'TOO', 'USE']):
                clean_tickers.append(ticker)
        
        tickers = list(set(clean_tickers))[:5]  # Remove duplicates and limit to 5
        
        # Extract user_id (simple pattern: u followed by alphanumeric)
        user_id = user_context.get('user_id')
        
        # Extract numbers for quantity and price
        numbers = re.findall(r'\b(\d+(?:\.\d+)?)\b', message)
        quantity = None
        price = None
        
        if numbers:
            # Look for price indicators
            if re.search(r'\b(at|@|\$)\s*(\d+(?:\.\d+)?)\b', message):
                price_match = re.search(r'\b(at|@|\$)\s*(\d+(?:\.\d+)?)\b', message)
                if price_match:
                    price = float(price_match.group(2))
            
            # Look for quantity indicators
            if re.search(r'\b(buy|sell|purchase)\s+(\d+)\b', message_lower):
                qty_match = re.search(r'\b(buy|sell|purchase)\s+(\d+)\b', message_lower)
                if qty_match:
                    quantity = int(qty_match.group(2))
        
        # Determine category based on keywords
        category = IntentCategory.UNKNOWN
        
        # Check for specific categories in order of specificity
        # First check for portfolio recommendation (more specific than shortlist)
        if ('what should i buy' in message_lower or 'portfolio advice' in message_lower or 
            'investment advice' in message_lower):
            category = IntentCategory.PORTFOLIO_RECOMMENDATION
        elif any(keyword in message_lower for keyword in self.keyword_mappings['SHORTLIST']):
            category = IntentCategory.SHORTLIST
        elif any(keyword in message_lower for keyword in self.keyword_mappings['USER_PORTFOLIO']):
            category = IntentCategory.USER_PORTFOLIO
        # Check for news categories - be more specific about ticker vs general news
        elif 'news on' in message_lower or 'news about' in message_lower:
            # If there are valid tickers (not just common words), it's ticker-specific news
            valid_tickers = [t for t in tickers if t in ['AAPL', 'TSLA', 'MSFT', 'GOOGL', 'AMZN', 'NVDA', 'META', 'NFLX', 'AMD', 'INTC']]
            if valid_tickers:
                category = IntentCategory.FETCH_NEWS_TICKER
            else:
                category = IntentCategory.FETCH_NEWS
        elif any(keyword in message_lower for keyword in self.keyword_mappings['FETCH_NEWS']):
            category = IntentCategory.FETCH_NEWS
        elif any(keyword in message_lower for keyword in self.keyword_mappings['FETCH_STOCK_PRICE']):
            if tickers:
                category = IntentCategory.FETCH_STOCK_PRICE
        elif price is not None or quantity is not None:
            if any(keyword in message_lower for keyword in ['buy', 'sell']):
                category = IntentCategory.USER_ORDER
        elif any(keyword in message_lower for keyword in self.keyword_mappings['USER_TRADE']):
            category = IntentCategory.USER_TRADE
        elif any(keyword in message_lower for keyword in self.keyword_mappings['STOCK_RECOMMENDATION']):
            category = IntentCategory.STOCK_RECOMMENDATION
        elif any(keyword in message_lower for keyword in self.keyword_mappings['PORTFOLIO_RECOMMENDATION']):
            category = IntentCategory.PORTFOLIO_RECOMMENDATION
        elif tickers and any(keyword in message_lower for keyword in ['price', 'quote', 'current']):
            category = IntentCategory.FETCH_STOCK_PRICE
        
        # Extract trade action
        trade_action = None
        if category in [IntentCategory.USER_TRADE, IntentCategory.USER_ORDER]:
            if 'buy' in message_lower or 'purchase' in message_lower:
                trade_action = TradeAction.BUY
            elif 'sell' in message_lower:
                trade_action = TradeAction.SELL
            elif 'close' in message_lower:
                trade_action = TradeAction.CLOSE
        
        # Extract query for news categories
        query = None
        if category in [IntentCategory.FETCH_NEWS, IntentCategory.FETCH_NEWS_TICKER]:
            # Extract topic after "news about" or "news on"
            query_match = re.search(r'news\s+(?:about|on)\s+([^.!?]+)', message_lower)
            if query_match:
                query = query_match.group(1).strip()
            else:
                # For general news requests, extract key terms and clean them
                if 'financial' in message_lower:
                    query = 'financial news'
                elif 'market' in message_lower:
                    query = 'market news'
                elif 'economy' in message_lower:
                    query = 'economic news'
                elif 'stock' in message_lower:
                    query = 'stock market news'
                else:
                    # Try to extract meaningful terms from the question
                    # Remove common question words and get key terms
                    clean_message = re.sub(r'\b(what|are|the|latest|news|show|me|get|find)\b', '', message_lower)
                    clean_message = re.sub(r'[?!.]', '', clean_message).strip()
                    if clean_message:
                        query = clean_message
                    else:
                        query = 'financial news'  # Default fallback
        
        return IntentResult(
            category=category,
            tickers=tickers,
            user_id=user_id,
            query=query,
            trade_action=trade_action,
            quantity=quantity,
            price=price
        )

# Global instance
intent_service = IntentService()
