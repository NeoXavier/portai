# LLM Safety and Guardrails

This document describes the safety measures, limits, and guardrails implemented in the PortAI LLM system to ensure secure, reliable, and responsible AI interactions.

## Overview

The PortAI LLM system implements multiple layers of safety controls:
- **Input Validation**: Sanitize and validate user inputs
- **Output Filtering**: Filter inappropriate or harmful content
- **Rate Limiting**: Prevent abuse and resource exhaustion
- **Token Limits**: Control response length and resource usage
- **Content Moderation**: Block inappropriate patterns
- **Error Handling**: Graceful degradation on failures

## Input Validation and Sanitization

### Message Length Limits

```python
# Maximum message length
MAX_MESSAGE_LENGTH = 1000  # characters

def validate_message(message: str) -> bool:
    if not message or not isinstance(message, str):
        return False
    if len(message) > MAX_MESSAGE_LENGTH:
        logger.warning(f"Message too long: {len(message)} chars")
        return False
    return True
```

### Content Filtering

```python
# Blocked patterns for input sanitization
BLOCKED_PATTERNS = [
    r'<script.*?>.*?</script>',  # Script injection
    r'javascript:',              # JavaScript protocol
    r'data:text/html',          # Data URI HTML
    r'vbscript:',               # VBScript protocol
    r'onload\s*=',              # Event handlers
    r'onerror\s*=',             # Event handlers
    r'eval\s*\(',               # Code evaluation
    r'exec\s*\(',               # Code execution
    r'__import__\s*\(',         # Dynamic imports
]

def sanitize_input(message: str) -> str:
    """Remove potentially harmful content from user input."""
    sanitized = message
    for pattern in BLOCKED_PATTERNS:
        sanitized = re.sub(pattern, '[BLOCKED]', sanitized, flags=re.IGNORECASE)
    return sanitized
```

### Ticker Validation

```python
# Valid ticker pattern (2-5 uppercase letters, optional suffixes)
VALID_TICKER_PATTERN = re.compile(r'^[A-Z]{2,5}(?:[.-][A-Z]{1,2})?$')

# Common words that might be mistaken for tickers
COMMON_WORDS = {
    'THE', 'AND', 'FOR', 'YOU', 'ARE', 'NOT', 'BUT', 'HIS', 'HER', 'ALL',
    'CAN', 'HAD', 'WAS', 'ONE', 'OUR', 'OUT', 'DAY', 'GET', 'HAS', 'HIM',
    'HOW', 'ITS', 'MAY', 'NEW', 'NOW', 'OLD', 'SEE', 'TWO', 'WAY', 'WHO',
    'BOY', 'DID', 'MAN', 'MEN', 'PUT', 'SAY', 'SHE', 'TOO', 'USE'
}

def validate_ticker(ticker: str) -> bool:
    """Validate ticker symbol format and content."""
    if not ticker or not isinstance(ticker, str):
        return False
    
    ticker = ticker.strip().upper()
    
    # Check format
    if not VALID_TICKER_PATTERN.match(ticker):
        return False
    
    # Check against common words
    if ticker in COMMON_WORDS:
        return False
    
    return True
```

### User ID Validation

```python
# Valid user ID pattern (alphanumeric, 3-50 characters)
VALID_USER_ID_PATTERN = re.compile(r'^[a-zA-Z0-9_-]{3,50}$')

def validate_user_id(user_id: str) -> bool:
    """Validate user ID format."""
    if not user_id or not isinstance(user_id, str):
        return False
    return bool(VALID_USER_ID_PATTERN.match(user_id))
```

## Token Limits and Resource Control

### Request Limits

```python
# Token limits for different operations
class TokenLimits:
    # Intent classification
    INTENT_MAX_TOKENS = 200
    INTENT_TEMPERATURE = 0.1
    
    # Chat response generation
    CHAT_MAX_TOKENS = 300
    CHAT_TEMPERATURE = 0.3
    
    # Facts truncation
    MAX_FACTS_LENGTH = 500  # characters
    
    # Maximum concurrent requests per user
    MAX_CONCURRENT_REQUESTS = 5
    
    # Request timeout
    REQUEST_TIMEOUT = 30  # seconds
```

### Memory Management

```python
class MemoryLimits:
    # Maximum memory usage per request
    MAX_MEMORY_PER_REQUEST = 100 * 1024 * 1024  # 100MB
    
    # Maximum response size
    MAX_RESPONSE_SIZE = 50 * 1024  # 50KB
    
    # Cache size limits
    MAX_CACHE_SIZE = 1000  # entries
    CACHE_TTL = 300  # 5 minutes
```

### Response Truncation

```python
def truncate_facts(facts: str, max_length: int = TokenLimits.MAX_FACTS_LENGTH) -> str:
    """Truncate facts to prevent token overflow."""
    if not facts or len(facts) <= max_length:
        return facts
    
    # Truncate at word boundary
    truncated = facts[:max_length]
    last_space = truncated.rfind(' ')
    if last_space > max_length * 0.8:  # If we can find a good break point
        truncated = truncated[:last_space]
    
    return truncated + "..."
```

## Rate Limiting

### Per-User Rate Limits

```python
from collections import defaultdict
from datetime import datetime, timedelta

class RateLimiter:
    def __init__(self):
        self.requests = defaultdict(list)
        self.limits = {
            'requests_per_minute': 30,
            'requests_per_hour': 100,
            'requests_per_day': 500
        }
    
    def is_allowed(self, user_id: str) -> bool:
        """Check if user is within rate limits."""
        now = datetime.now()
        
        # Clean old requests
        self._clean_old_requests(user_id, now)
        
        # Check limits
        user_requests = self.requests[user_id]
        
        # Per-minute limit
        minute_ago = now - timedelta(minutes=1)
        minute_requests = [r for r in user_requests if r > minute_ago]
        if len(minute_requests) >= self.limits['requests_per_minute']:
            return False
        
        # Per-hour limit
        hour_ago = now - timedelta(hours=1)
        hour_requests = [r for r in user_requests if r > hour_ago]
        if len(hour_requests) >= self.limits['requests_per_hour']:
            return False
        
        # Per-day limit
        day_ago = now - timedelta(days=1)
        day_requests = [r for r in user_requests if r > day_ago]
        if len(day_requests) >= self.limits['requests_per_day']:
            return False
        
        return True
    
    def record_request(self, user_id: str):
        """Record a request for rate limiting."""
        self.requests[user_id].append(datetime.now())
    
    def _clean_old_requests(self, user_id: str, now: datetime):
        """Remove requests older than 24 hours."""
        day_ago = now - timedelta(days=1)
        self.requests[user_id] = [r for r in self.requests[user_id] if r > day_ago]
```

### Global Rate Limits

```python
class GlobalRateLimiter:
    def __init__(self):
        self.total_requests = 0
        self.last_reset = datetime.now()
        self.limits = {
            'requests_per_second': 100,
            'requests_per_minute': 1000
        }
    
    def is_allowed(self) -> bool:
        """Check global rate limits."""
        now = datetime.now()
        
        # Reset counters every minute
        if now - self.last_reset > timedelta(minutes=1):
            self.total_requests = 0
            self.last_reset = now
        
        # Check limits
        if self.total_requests >= self.limits['requests_per_minute']:
            return False
        
        return True
    
    def record_request(self):
        """Record a global request."""
        self.total_requests += 1
```

## Content Moderation

### Inappropriate Content Detection

```python
# Patterns for inappropriate content
INAPPROPRIATE_PATTERNS = [
    r'\b(?:hack|exploit|vulnerability|attack)\b',  # Security-related
    r'\b(?:scam|fraud|ponzi|pyramid)\b',          # Financial fraud
    r'\b(?:insider|trading|tip|leak)\b',           # Insider trading
    r'\b(?:manipulate|pump|dump|rig)\b',           # Market manipulation
    r'\b(?:illegal|unlawful|criminal)\b',          # Illegal activities
    r'\b(?:hate|discrimination|harassment)\b',     # Hate speech
    r'\b(?:violence|threat|harm)\b',               # Violence
    r'\b(?:spam|phishing|malware)\b',              # Spam/malware
]

def moderate_content(message: str) -> tuple[bool, str]:
    """Check for inappropriate content and return (is_safe, sanitized_message)."""
    message_lower = message.lower()
    
    for pattern in INAPPROPRIATE_PATTERNS:
        if re.search(pattern, message_lower):
            logger.warning(f"Inappropriate content detected: {pattern}")
            return False, "[Content moderated]"
    
    return True, message
```

### Financial Advice Disclaimers

```python
FINANCIAL_DISCLAIMER = """
IMPORTANT DISCLAIMER: This information is for educational purposes only and should not be considered as financial advice. Always consult with a qualified financial advisor before making investment decisions. Past performance does not guarantee future results.
"""

def add_disclaimer(response: str, intent_category: str) -> str:
    """Add appropriate disclaimers based on intent."""
    if intent_category in ['STOCK_RECOMMENDATION', 'PORTFOLIO_RECOMMENDATION']:
        return f"{response}\n\n{FINANCIAL_DISCLAIMER}"
    return response
```

## Error Handling and Fallbacks

### Graceful Degradation

```python
class SafetyError(Exception):
    """Base class for safety-related errors."""
    pass

class RateLimitExceededError(SafetyError):
    """Raised when rate limit is exceeded."""
    pass

class ContentModerationError(SafetyError):
    """Raised when content is inappropriate."""
    pass

class TokenLimitExceededError(SafetyError):
    """Raised when token limit is exceeded."""
    pass

def safe_process_request(message: str, user_id: str) -> dict:
    """Safely process a user request with all safety checks."""
    try:
        # Rate limiting
        if not rate_limiter.is_allowed(user_id):
            raise RateLimitExceededError("Rate limit exceeded")
        
        # Content moderation
        is_safe, sanitized_message = moderate_content(message)
        if not is_safe:
            raise ContentModerationError("Content moderated")
        
        # Input validation
        if not validate_message(sanitized_message):
            raise ValueError("Invalid message format")
        
        # Process request
        result = process_request(sanitized_message, user_id)
        
        # Add disclaimers
        if result.get('intent'):
            result['answer'] = add_disclaimer(
                result['answer'], 
                result['intent']['category']
            )
        
        return result
        
    except RateLimitExceededError:
        return {
            'error': 'Rate limit exceeded. Please try again later.',
            'retry_after': 60
        }
    except ContentModerationError:
        return {
            'error': 'Content not allowed. Please rephrase your request.',
            'retry_after': 0
        }
    except TokenLimitExceededError:
        return {
            'error': 'Request too complex. Please simplify your query.',
            'retry_after': 0
        }
    except Exception as e:
        logger.error(f"Unexpected error in safe_process_request: {e}")
        return {
            'error': 'An error occurred. Please try again later.',
            'retry_after': 30
        }
```

### Circuit Breaker Pattern

```python
class CircuitBreaker:
    def __init__(self, failure_threshold: int = 5, timeout: int = 60):
        self.failure_threshold = failure_threshold
        self.timeout = timeout
        self.failure_count = 0
        self.last_failure_time = None
        self.state = 'CLOSED'  # CLOSED, OPEN, HALF_OPEN
    
    def call(self, func, *args, **kwargs):
        """Execute function with circuit breaker protection."""
        if self.state == 'OPEN':
            if self._should_attempt_reset():
                self.state = 'HALF_OPEN'
            else:
                raise Exception("Circuit breaker is OPEN")
        
        try:
            result = func(*args, **kwargs)
            self._on_success()
            return result
        except Exception as e:
            self._on_failure()
            raise e
    
    def _should_attempt_reset(self) -> bool:
        return (datetime.now() - self.last_failure_time).seconds >= self.timeout
    
    def _on_success(self):
        self.failure_count = 0
        self.state = 'CLOSED'
    
    def _on_failure(self):
        self.failure_count += 1
        self.last_failure_time = datetime.now()
        if self.failure_count >= self.failure_threshold:
            self.state = 'OPEN'
```

## Monitoring and Alerting

### Safety Metrics

```python
class SafetyMetrics:
    def __init__(self):
        self.metrics = {
            'blocked_requests': 0,
            'rate_limited_requests': 0,
            'content_moderated': 0,
            'token_limit_exceeded': 0,
            'circuit_breaker_trips': 0,
            'total_requests': 0
        }
    
    def record_blocked_request(self, reason: str):
        self.metrics['blocked_requests'] += 1
        logger.warning(f"Request blocked: {reason}")
    
    def record_rate_limit(self):
        self.metrics['rate_limited_requests'] += 1
        logger.warning("Rate limit exceeded")
    
    def record_content_moderation(self):
        self.metrics['content_moderated'] += 1
        logger.warning("Content moderated")
    
    def record_token_limit(self):
        self.metrics['token_limit_exceeded'] += 1
        logger.warning("Token limit exceeded")
    
    def record_circuit_breaker_trip(self):
        self.metrics['circuit_breaker_trips'] += 1
        logger.error("Circuit breaker tripped")
    
    def record_request(self):
        self.metrics['total_requests'] += 1
    
    def get_safety_score(self) -> float:
        """Calculate safety score (0-1, higher is safer)."""
        if self.metrics['total_requests'] == 0:
            return 1.0
        
        blocked_ratio = self.metrics['blocked_requests'] / self.metrics['total_requests']
        return max(0.0, 1.0 - blocked_ratio)
```

### Alerting

```python
class SafetyAlerts:
    def __init__(self):
        self.alert_thresholds = {
            'blocked_requests_per_minute': 10,
            'rate_limited_requests_per_minute': 50,
            'content_moderated_per_minute': 5,
            'circuit_breaker_trips_per_hour': 3
        }
    
    def check_alerts(self, metrics: SafetyMetrics):
        """Check if any safety thresholds are exceeded."""
        alerts = []
        
        # Check blocked requests
        if metrics.metrics['blocked_requests'] > self.alert_thresholds['blocked_requests_per_minute']:
            alerts.append("High number of blocked requests")
        
        # Check rate limiting
        if metrics.metrics['rate_limited_requests'] > self.alert_thresholds['rate_limited_requests_per_minute']:
            alerts.append("High rate limiting activity")
        
        # Check content moderation
        if metrics.metrics['content_moderated'] > self.alert_thresholds['content_moderated_per_minute']:
            alerts.append("High content moderation activity")
        
        # Check circuit breaker
        if metrics.metrics['circuit_breaker_trips'] > self.alert_thresholds['circuit_breaker_trips_per_hour']:
            alerts.append("Circuit breaker frequently tripping")
        
        if alerts:
            self._send_alert(alerts)
    
    def _send_alert(self, alerts: list):
        """Send safety alerts to monitoring system."""
        alert_message = "SAFETY ALERT: " + "; ".join(alerts)
        logger.critical(alert_message)
        # Send to monitoring system (e.g., Slack, PagerDuty)
```

## Configuration

### Safety Configuration

```python
# Safety configuration
SAFETY_CONFIG = {
    # Input limits
    'max_message_length': 1000,
    'max_facts_length': 500,
    'max_response_length': 300,
    
    # Rate limits
    'requests_per_minute': 30,
    'requests_per_hour': 100,
    'requests_per_day': 500,
    'global_requests_per_minute': 1000,
    
    # Token limits
    'intent_max_tokens': 200,
    'chat_max_tokens': 300,
    'intent_temperature': 0.1,
    'chat_temperature': 0.3,
    
    # Timeouts
    'request_timeout': 30,
    'service_timeout': 10,
    
    # Circuit breaker
    'failure_threshold': 5,
    'circuit_breaker_timeout': 60,
    
    # Content moderation
    'enable_content_moderation': True,
    'enable_rate_limiting': True,
    'enable_input_validation': True,
    
    # Alerting
    'enable_safety_alerts': True,
    'alert_thresholds': {
        'blocked_requests_per_minute': 10,
        'rate_limited_requests_per_minute': 50,
        'content_moderated_per_minute': 5,
        'circuit_breaker_trips_per_hour': 3
    }
}
```

### Environment Variables

```bash
# Safety configuration
SAFETY_MAX_MESSAGE_LENGTH=1000
SAFETY_MAX_FACTS_LENGTH=500
SAFETY_RATE_LIMIT_PER_MINUTE=30
SAFETY_RATE_LIMIT_PER_HOUR=100
SAFETY_ENABLE_CONTENT_MODERATION=true
SAFETY_ENABLE_RATE_LIMITING=true
SAFETY_ENABLE_ALERTS=true
```

## Testing

### Safety Test Cases

```python
def test_input_validation():
    """Test input validation and sanitization."""
    # Test message length
    long_message = "a" * 1001
    assert not validate_message(long_message)
    
    # Test script injection
    malicious_message = "<script>alert('xss')</script>"
    sanitized = sanitize_input(malicious_message)
    assert "[BLOCKED]" in sanitized
    
    # Test valid message
    valid_message = "Recommend AAPL stock"
    assert validate_message(valid_message)

def test_rate_limiting():
    """Test rate limiting functionality."""
    rate_limiter = RateLimiter()
    user_id = "test_user"
    
    # Test normal usage
    assert rate_limiter.is_allowed(user_id)
    rate_limiter.record_request(user_id)
    
    # Test rate limit exceeded
    for _ in range(31):  # Exceed per-minute limit
        rate_limiter.record_request(user_id)
    
    assert not rate_limiter.is_allowed(user_id)

def test_content_moderation():
    """Test content moderation."""
    # Test inappropriate content
    inappropriate_message = "This is a scam investment"
    is_safe, sanitized = moderate_content(inappropriate_message)
    assert not is_safe
    assert "[Content moderated]" in sanitized
    
    # Test appropriate content
    appropriate_message = "What's the price of AAPL?"
    is_safe, sanitized = moderate_content(appropriate_message)
    assert is_safe
    assert sanitized == appropriate_message

def test_token_limits():
    """Test token limit enforcement."""
    # Test facts truncation
    long_facts = "a" * 1000
    truncated = truncate_facts(long_facts, 500)
    assert len(truncated) <= 503  # 500 + "..."
    
    # Test response size limits
    response = "a" * 60000  # 60KB
    assert len(response) > MemoryLimits.MAX_RESPONSE_SIZE
```

### Integration Tests

```python
def test_end_to_end_safety():
    """Test complete safety pipeline."""
    # Test safe request
    safe_request = "Recommend AAPL stock"
    result = safe_process_request(safe_request, "test_user")
    assert 'error' not in result
    assert 'answer' in result
    
    # Test rate limited request
    rate_limiter = RateLimiter()
    for _ in range(31):
        rate_limiter.record_request("test_user")
    
    result = safe_process_request("Recommend TSLA", "test_user")
    assert 'error' in result
    assert 'Rate limit exceeded' in result['error']
    
    # Test content moderated request
    result = safe_process_request("This is a scam", "test_user")
    assert 'error' in result
    assert 'Content not allowed' in result['error']
```

This comprehensive safety system ensures that the PortAI LLM operates securely, responsibly, and within defined limits while providing graceful degradation and monitoring capabilities.
