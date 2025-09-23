# llm_client_ollama.py - Ollama client adapter
"""
Ollama client adapter for LLM operations with chat and classification functionality.
Provides both Python ollama package integration and HTTP fallback.
"""

import os
import json
import logging
import time
import requests
from typing import Dict, List, Optional, Any
from urllib.parse import urljoin

from ..core.llm_exceptions import (
    LLMProviderError, 
    LLMTimeoutError, 
    ClassificationFormatError,
    LLMValidationError
)
from ..core.metrics import get_metrics_collector, record_llm_call

logger = logging.getLogger(__name__)

class OllamaClient:
    """
    Ollama client adapter for LLM operations.
    
    Supports both Python ollama package and HTTP fallback.
    Provides chat functionality and intent classification.
    """
    
    def __init__(
        self, 
        host: str = None, 
        model: str = None, 
        timeout: int = None,
        max_retries: int = 3,
        retry_delay: float = 1.0
    ):
        """
        Initialize Ollama client.
        
        Args:
            host: Ollama host URL
            model: Model name to use
            timeout: Request timeout in seconds
            max_retries: Maximum number of retries for failed requests
            retry_delay: Delay between retries in seconds
        """
        self.host = host or os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434")
        self.model = model or os.getenv("LLM_MODEL", "deepseek-r1:1.5b")
        self.timeout = timeout or int(os.getenv("LLM_TIMEOUT_S", "30"))
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        
        # Remove trailing slash from host
        if self.host.endswith('/'):
            self.host = self.host[:-1]
        
        # Try to import ollama package, fallback to HTTP if not available
        self.use_ollama_package = self._check_ollama_package()
        
        logger.info(f"Initialized OllamaClient: host={self.host}, model={self.model}, "
                   f"timeout={self.timeout}s, package_available={self.use_ollama_package}")
    
    def _check_ollama_package(self) -> bool:
        """Check if Python ollama package is available."""
        try:
            import ollama
            return True
        except ImportError:
            logger.warning("Python ollama package not available, using HTTP fallback")
            return False
    
    def _get_request_headers(self, request_id: str = None) -> Dict[str, str]:
        """Get HTTP headers for requests."""
        headers = {
            "Content-Type": "application/json",
            "User-Agent": "PortAI-OllamaClient/1.0"
        }
        if request_id:
            headers["X-Request-ID"] = request_id
        return headers
    
    def _make_http_request(
        self, 
        endpoint: str, 
        payload: Dict[str, Any], 
        request_id: str = None
    ) -> Dict[str, Any]:
        """
        Make HTTP request to Ollama with retries and error handling.
        
        Args:
            endpoint: API endpoint (e.g., '/api/chat')
            payload: Request payload
            request_id: Request correlation ID for logging
            
        Returns:
            Response data as dictionary
            
        Raises:
            LLMProviderError: For connection or server errors
            LLMTimeoutError: For timeout errors
        """
        url = urljoin(self.host, endpoint)
        headers = self._get_request_headers(request_id)
        
        last_exception = None
        
        for attempt in range(self.max_retries + 1):
            try:
                logger.debug(f"Making HTTP request to {url} (attempt {attempt + 1})")
                
                response = requests.post(
                    url,
                    json=payload,
                    headers=headers,
                    timeout=self.timeout
                )
                
                # Handle different status codes
                if response.status_code == 200:
                    return response.json()
                elif response.status_code == 429:
                    # Rate limited, retry with backoff
                    if attempt < self.max_retries:
                        wait_time = self.retry_delay * (2 ** attempt)
                        logger.warning(f"Rate limited, retrying in {wait_time}s")
                        time.sleep(wait_time)
                        continue
                    else:
                        raise LLMProviderError(
                            "Rate limit exceeded", 
                            provider="ollama", 
                            status_code=429
                        )
                elif response.status_code >= 500:
                    # Server error, retry
                    if attempt < self.max_retries:
                        wait_time = self.retry_delay * (2 ** attempt)
                        logger.warning(f"Server error {response.status_code}, retrying in {wait_time}s")
                        time.sleep(wait_time)
                        continue
                    else:
                        raise LLMProviderError(
                            f"Server error: {response.status_code}", 
                            provider="ollama", 
                            status_code=response.status_code
                        )
                else:
                    raise LLMProviderError(
                        f"Request failed: {response.status_code}", 
                        provider="ollama", 
                        status_code=response.status_code
                    )
                    
            except requests.exceptions.Timeout as e:
                last_exception = LLMTimeoutError(
                    f"Request timeout after {self.timeout}s", 
                    timeout_seconds=self.timeout
                )
                if attempt < self.max_retries:
                    logger.warning(f"Request timeout, retrying in {self.retry_delay}s")
                    time.sleep(self.retry_delay)
                    continue
                else:
                    raise last_exception
                    
            except requests.exceptions.ConnectionError as e:
                last_exception = LLMProviderError(
                    f"Cannot connect to Ollama at {self.host}", 
                    provider="ollama"
                )
                if attempt < self.max_retries:
                    logger.warning(f"Connection error, retrying in {self.retry_delay}s")
                    time.sleep(self.retry_delay)
                    continue
                else:
                    raise last_exception
                    
            except requests.exceptions.RequestException as e:
                raise LLMProviderError(
                    f"Request error: {str(e)}", 
                    provider="ollama"
                )
        
        # If we get here, all retries failed
        if last_exception:
            raise last_exception
        else:
            raise LLMProviderError("Unknown error after retries", provider="ollama")
    
    def chat(
        self, 
        messages: List[Dict[str, str]], 
        temperature: float = 0.2, 
        max_tokens: int = 512,
        request_id: str = None
    ) -> str:
        """
        Send chat messages to the Ollama model.
        
        Args:
            messages: List of message dictionaries with 'role' and 'content' keys
            temperature: Sampling temperature (0.0 to 1.0)
            max_tokens: Maximum tokens to generate
            request_id: Request correlation ID for logging
            
        Returns:
            Generated text response
            
        Raises:
            LLMProviderError: For connection or server errors
            LLMTimeoutError: For timeout errors
            LLMValidationError: For invalid input
        """
        if not messages:
            raise LLMValidationError("Messages list cannot be empty", field="messages")
        
        if not isinstance(messages, list):
            raise LLMValidationError("Messages must be a list", field="messages")
        
        for i, msg in enumerate(messages):
            if not isinstance(msg, dict):
                raise LLMValidationError(f"Message {i} must be a dictionary", field=f"messages[{i}]")
            if "role" not in msg or "content" not in msg:
                raise LLMValidationError(f"Message {i} missing 'role' or 'content'", field=f"messages[{i}]")
        
        logger.info(f"Chat request: {len(messages)} messages, model={self.model}, request_id={request_id}")
        
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens
            }
        }
        
        # Start timing for metrics
        start_time = time.time()
        metrics_collector = get_metrics_collector()
        
        try:
            if self.use_ollama_package:
                # Use Python ollama package
                import ollama
                client = ollama.Client(host=self.host)
                response = client.chat(
                    model=self.model,
                    messages=messages,
                    options={
                        "temperature": temperature,
                        "num_predict": max_tokens
                    },
                    think = False
                )
                result = response['message']['content']
            else:
                # Use HTTP fallback
                response_data = self._make_http_request("/api/chat", payload, request_id)
                result = response_data['message']['content']
            
            # Record metrics for successful request
            latency_ms = (time.time() - start_time) * 1000
            record_llm_call(request_id or "unknown", self.model, "chat", latency_ms, success=True)
            
            logger.debug(f"Chat response length: {len(result)} characters")
            return result
            
        except Exception as e:
            # Record metrics for failed request
            latency_ms = (time.time() - start_time) * 1000
            record_llm_call(request_id or "unknown", self.model, "chat", latency_ms, success=False)
            
            logger.error(f"Chat request failed: {e}")
            if isinstance(e, (LLMProviderError, LLMTimeoutError)):
                raise
            else:
                raise LLMProviderError(f"Chat request failed: {str(e)}", provider="ollama")
    
    def classify(self, message: str, request_id: str = None) -> Dict[str, Any]:
        """
        Classify user message into intent categories.
        
        Args:
            message: User message to classify
            request_id: Request correlation ID for logging
            
        Returns:
            Dictionary with keys: category, tickers, query
            
        Raises:
            LLMProviderError: For connection or server errors
            LLMTimeoutError: For timeout errors
            ClassificationFormatError: For invalid JSON response
            LLMValidationError: For invalid input
        """
        if not message or not isinstance(message, str):
            raise LLMValidationError("Message must be a non-empty string", field="message")
        
        logger.info(f"Classification request: message='{message[:50]}...', request_id={request_id}")
        
        # Start timing for metrics
        start_time = time.time()
        metrics_collector = get_metrics_collector()
        
        # System prompt for strict JSON classification
        system_prompt = """You are a financial assistant that classifies user queries.

IMPORTANT: You must respond with ONLY a valid JSON object. Do not include any other text, explanations, or formatting.

Classify the user message into one of these categories:
- stock_prediction: Questions about stock price predictions, market analysis, or investment advice
- market_news: Questions about market news, financial news, or current events
- greeting: Greetings, introductions, or casual conversation

Also extract any stock tickers mentioned and the core query.

Respond with ONLY this exact JSON format:
{"category": "category_name", "tickers": ["TICKER1", "TICKER2"], "query": "extracted_query"}

Examples:
- "What do you think about AAPL stock?" → {"category": "stock_prediction", "tickers": ["AAPL"], "query": "AAPL stock analysis"}
- "Any news about Tesla?" → {"category": "market_news", "tickers": ["TSLA"], "query": "Tesla news"}
- "Hello, how are you?" → {"category": "greeting", "tickers": [], "query": "greeting"}

CRITICAL: Respond with ONLY the JSON object. No other text."""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": message}
        ]
        
        try:
            # Get classification response
            response_text = self.chat(
                messages=messages,
                temperature=0.1,  # Low temperature for consistent classification
                max_tokens=200,   # Short response for classification
                request_id=request_id
            )
            
            logger.debug(f"Raw classification response: {response_text}")
            
            # Parse JSON response
            try:
                # Clean up response text (remove any non-JSON content)
                response_text = response_text.strip()
                
                # Remove <think> tags if present (handle both opening and closing tags)
                import re
                response_text = re.sub(r'<think>.*?</think>', '', response_text, flags=re.DOTALL)
                response_text = re.sub(r'<think>.*$', '', response_text, flags=re.DOTALL)  # Handle unclosed tags
                response_text = response_text.strip()
                
                # Look for JSON object in the response
                json_match = re.search(r'\{[^}]*\}', response_text)
                if json_match:
                    json_text = json_match.group(0)
                else:
                    # Fallback: find first { and last }
                    start_idx = response_text.find('{')
                    end_idx = response_text.rfind('}')
                    
                    if start_idx == -1 or end_idx == -1 or start_idx >= end_idx:
                        # If no JSON found, try to create a reasonable default based on the message
                        if any(word in message.lower() for word in ['stock', 'share', 'invest', 'buy', 'sell', 'price', 'market']):
                            classification = {"category": "stock_prediction", "tickers": [], "query": message}
                        elif any(word in message.lower() for word in ['news', 'update', 'happening', 'event']):
                            classification = {"category": "market_news", "tickers": [], "query": message}
                        else:
                            classification = {"category": "greeting", "tickers": [], "query": message}
                    else:
                        json_text = response_text[start_idx:end_idx + 1]
                        classification = json.loads(json_text)
                
                if 'classification' not in locals():
                    classification = json.loads(json_text)
                
                # Validate required fields
                required_fields = ["category", "tickers", "query"]
                for field in required_fields:
                    if field not in classification:
                        raise ClassificationFormatError(
                            f"Missing required field: {field}",
                            raw_response=response_text
                        )
                
                # Validate category
                valid_categories = ["stock_prediction", "market_news", "greeting"]
                if classification["category"] not in valid_categories:
                    raise ClassificationFormatError(
                        f"Invalid category: {classification['category']}. Must be one of: {valid_categories}",
                        raw_response=response_text
                    )
                
                # Ensure tickers is a list
                if not isinstance(classification["tickers"], list):
                    classification["tickers"] = []
                
                # Ensure query is a string
                if not isinstance(classification["query"], str):
                    classification["query"] = message
                
                # Record metrics for successful classification
                latency_ms = (time.time() - start_time) * 1000
                record_llm_call(request_id or "unknown", self.model, "classify", latency_ms, success=True)
                
                logger.info(f"Classification result: {classification}")
                return classification
                
            except json.JSONDecodeError as e:
                raise ClassificationFormatError(
                    f"Invalid JSON in classification response: {str(e)}",
                    raw_response=response_text
                )
                
        except Exception as e:
            # Record metrics for failed classification
            latency_ms = (time.time() - start_time) * 1000
            record_llm_call(request_id or "unknown", self.model, "classify", latency_ms, success=False)
            
            logger.error(f"Classification request failed: {e}")
            if isinstance(e, (LLMProviderError, LLMTimeoutError, ClassificationFormatError, LLMValidationError)):
                raise
            else:
                raise LLMProviderError(f"Classification request failed: {str(e)}", provider="ollama")

# Global instance
llm_client = OllamaClient()
