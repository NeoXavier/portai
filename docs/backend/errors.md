# Backend Error Handling Documentation

This document describes the error handling system, error models, and HTTP status code mapping for the PortAI backend API.

## Error Handling Architecture

The PortAI backend implements a comprehensive error handling system with:

- **Custom Exception Classes** - Domain-specific exceptions
- **Global Exception Handlers** - Centralized error processing
- **Standardized Error Responses** - Consistent error format
- **HTTP Status Code Mapping** - Proper REST semantics
- **Request Tracking** - Error correlation with request IDs

## Custom Exception Classes

### 1. NotFoundError
**Purpose**: Raised when a requested resource is not found.

```python
class NotFoundError(Exception):
    def __init__(self, message: str, resource_type: str = "Resource"):
        self.message = message
        self.resource_type = resource_type
        super().__init__(self.message)
```

**Usage Examples**:
```python
# User not found
raise NotFoundError("User with ID 'user123' not found", "User")

# Stock data not found
raise NotFoundError("No price data available for ticker 'INVALID'", "Stock Data")

# Portfolio not found
raise NotFoundError("Portfolio not found for user 'user123'", "Portfolio")
```

**HTTP Status**: 404 Not Found

### 2. ValidationError
**Purpose**: Raised when input validation fails.

```python
class ValidationError(Exception):
    def __init__(self, message: str, field: Optional[str] = None):
        self.message = message
        self.field = field
        super().__init__(self.message)
```

**Usage Examples**:
```python
# Invalid ticker format
raise ValidationError("Invalid ticker symbol format", "ticker")

# Invalid trade parameters
raise ValidationError("Shares must be positive integer", "shares")

# Invalid user input
raise ValidationError("Email format is invalid", "email")
```

**HTTP Status**: 400 Bad Request

### 3. ProviderError
**Purpose**: Raised when external services (Yahoo Finance, NewsAPI, Ollama) fail.

```python
class ProviderError(Exception):
    def __init__(self, message: str, provider: str = "Unknown"):
        self.message = message
        self.provider = provider
        super().__init__(self.message)
```

**Usage Examples**:
```python
# Yahoo Finance API failure
raise ProviderError("Failed to fetch price data", "Yahoo Finance")

# NewsAPI failure
raise ProviderError("News service unavailable", "NewsAPI")

# Ollama LLM failure
raise ProviderError("LLM service timeout", "Ollama")
```

**HTTP Status**: 502 Bad Gateway

### 4. RateLimitError
**Purpose**: Raised when API rate limits are exceeded.

```python
class RateLimitError(Exception):
    def __init__(self, message: str, retry_after: Optional[int] = None):
        self.message = message
        self.retry_after = retry_after
        super().__init__(self.message)
```

**Usage Examples**:
```python
# API rate limit exceeded
raise RateLimitError("Rate limit exceeded", retry_after=60)

# User rate limit exceeded
raise RateLimitError("Too many requests from user", retry_after=300)
```

**HTTP Status**: 429 Too Many Requests

## Error Response Model

All errors follow a standardized response format:

```python
class ErrorResponse(BaseModel):
    error: ErrorDetail
    request_id: Optional[str] = None

class ErrorDetail(BaseModel):
    type: str
    message: str
    timestamp: datetime
    status_code: int
    details: Optional[Dict[str, Any]] = None
```

### Example Error Response

```json
{
  "error": {
    "type": "NotFoundError",
    "message": "User with ID 'user123' not found",
    "timestamp": "2024-12-19T15:30:00Z",
    "status_code": 404,
    "details": {
      "resource_type": "User",
      "resource_id": "user123"
    }
  },
  "request_id": "req_67890"
}
```

## HTTP Status Code Mapping

| HTTP Status | Error Type | Description | Usage |
|-------------|------------|-------------|-------|
| **400 Bad Request** | `ValidationError` | Invalid request parameters | Missing required fields, invalid formats |
| **404 Not Found** | `NotFoundError` | Resource not found | User, ticker, portfolio not found |
| **422 Unprocessable Entity** | `RequestValidationError` | FastAPI validation errors | Pydantic model validation failures |
| **429 Too Many Requests** | `RateLimitError` | Rate limit exceeded | API or user rate limits |
| **500 Internal Server Error** | `InternalError` | Unexpected server error | Unhandled exceptions |
| **502 Bad Gateway** | `ProviderError` | External service failure | Yahoo Finance, NewsAPI, Ollama errors |
| **503 Service Unavailable** | `ServiceUnavailable` | Service temporarily unavailable | Database, LLM service down |

## Exception Handlers

### 1. NotFoundError Handler
```python
async def not_found_exception_handler(request: Request, exc: NotFoundError) -> JSONResponse:
    request_id = getattr(request.state, 'request_id', None)
    
    logger.warning(f"Resource not found: {exc.message} (Request ID: {request_id})")
    
    return create_error_response(
        status_code=404,
        message=exc.message,
        error_type="NotFoundError",
        request_id=request_id
    )
```

### 2. ValidationError Handler
```python
async def validation_exception_handler(request: Request, exc: ValidationError) -> JSONResponse:
    request_id = getattr(request.state, 'request_id', None)
    
    logger.warning(f"Validation error: {exc.message} (Request ID: {request_id})")
    
    details = {}
    if exc.field:
        details["field"] = exc.field
    
    return create_error_response(
        status_code=400,
        message=exc.message,
        error_type="ValidationError",
        details=details,
        request_id=request_id
    )
```

### 3. ProviderError Handler
```python
async def provider_error_handler(request: Request, exc: ProviderError) -> JSONResponse:
    request_id = getattr(request.state, 'request_id', None)
    
    logger.error(f"Provider error ({exc.provider}): {exc.message} (Request ID: {request_id})")
    
    return create_error_response(
        status_code=502,
        message=f"External provider error: {exc.message}",
        error_type="ProviderError",
        details={"provider": exc.provider},
        request_id=request_id
    )
```

### 4. RateLimitError Handler
```python
async def rate_limit_handler(request: Request, exc: RateLimitError) -> JSONResponse:
    request_id = getattr(request.state, 'request_id', None)
    
    logger.warning(f"Rate limit exceeded: {exc.message} (Request ID: {request_id})")
    
    details = {}
    if exc.retry_after:
        details["retry_after_seconds"] = exc.retry_after
    
    response = create_error_response(
        status_code=429,
        message=exc.message,
        error_type="RateLimitError",
        details=details,
        request_id=request_id
    )
    
    # Add Retry-After header
    if exc.retry_after:
        response.headers["Retry-After"] = str(exc.retry_after)
    
    return response
```

### 5. Generic Exception Handler
```python
async def generic_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    request_id = getattr(request.state, 'request_id', None)
    
    logger.error(f"Unhandled exception: {str(exc)} (Request ID: {request_id})")
    logger.error(f"Traceback: {traceback.format_exc()}")
    
    return create_error_response(
        status_code=500,
        message="Internal server error",
        error_type="InternalError",
        request_id=request_id
    )
```

## Error Handling by Endpoint

### Chat Endpoints

#### POST `/api/chat/`
**Potential Errors**:
- `400 Bad Request` - Invalid message format
- `503 Service Unavailable` - LLM service down
- `500 Internal Server Error` - Unexpected processing error

**Example Error Response**:
```json
{
  "error": {
    "type": "LLMProviderError",
    "message": "LLM service timeout after 30 seconds",
    "timestamp": "2024-12-19T15:30:00Z",
    "status_code": 503,
    "details": {
      "provider": "Ollama",
      "timeout_seconds": 30
    }
  },
  "request_id": "req_12345"
}
```

### User Management Endpoints

#### GET `/api/users/{user_id}`
**Potential Errors**:
- `404 Not Found` - User not found
- `500 Internal Server Error` - Database error

**Example Error Response**:
```json
{
  "error": {
    "type": "NotFoundError",
    "message": "User with ID 'user123' not found",
    "timestamp": "2024-12-19T15:30:00Z",
    "status_code": 404,
    "details": {
      "resource_type": "User",
      "resource_id": "user123"
    }
  },
  "request_id": "req_67890"
}
```

#### POST `/api/users/{user_id}/trade`
**Potential Errors**:
- `400 Bad Request` - Invalid trade parameters
- `404 Not Found` - User not found
- `422 Unprocessable Entity` - Validation errors

**Example Error Response**:
```json
{
  "error": {
    "type": "ValidationError",
    "message": "Invalid trade parameters",
    "timestamp": "2024-12-19T15:30:00Z",
    "status_code": 422,
    "details": {
      "validation_errors": [
        {
          "field": "shares",
          "message": "ensure this value is greater than 0",
          "type": "value_error.number.not_gt"
        }
      ]
    }
  },
  "request_id": "req_11111"
}
```

### Data Fetching Endpoints

#### GET `/api/fetch/price/{ticker}`
**Potential Errors**:
- `404 Not Found` - Ticker not found or no data
- `502 Bad Gateway` - Yahoo Finance API error
- `429 Too Many Requests` - Rate limit exceeded

**Example Error Response**:
```json
{
  "error": {
    "type": "ProviderError",
    "message": "Failed to fetch price data from Yahoo Finance",
    "timestamp": "2024-12-19T15:30:00Z",
    "status_code": 502,
    "details": {
      "provider": "Yahoo Finance",
      "ticker": "INVALID"
    }
  },
  "request_id": "req_22222"
}
```

#### GET `/api/fetch/news`
**Potential Errors**:
- `429 Too Many Requests` - NewsAPI rate limit
- `502 Bad Gateway` - NewsAPI service error

**Example Error Response**:
```json
{
  "error": {
    "type": "RateLimitError",
    "message": "NewsAPI rate limit exceeded",
    "timestamp": "2024-12-19T15:30:00Z",
    "status_code": 429,
    "details": {
      "retry_after_seconds": 3600,
      "provider": "NewsAPI"
    }
  },
  "request_id": "req_33333"
}
```

### Recommendation Endpoints

#### POST `/api/recommend/stock/{ticker}`
**Potential Errors**:
- `404 Not Found` - Ticker not found
- `500 Internal Server Error` - ML model error

#### GET `/api/recommend/shortlist`
**Potential Errors**:
- `500 Internal Server Error` - Data processing error

## Error Logging

### Log Levels
- **WARNING** - Client errors (4xx status codes)
- **ERROR** - Server errors (5xx status codes)
- **DEBUG** - Detailed error information (development only)

### Log Format
```
2024-12-19 15:30:00 - backend.services.chat_orchestrator - ERROR - LLM provider error: Connection timeout (Request ID: req_12345)
```

### Request Correlation
All errors include request IDs for correlation:
- Generated by middleware for each request
- Included in error responses
- Used for log correlation and debugging

## Error Recovery Strategies

### 1. Retry Logic
```python
# External API retries
for attempt in range(max_retries):
    try:
        result = external_api_call()
        break
    except ProviderError as e:
        if attempt == max_retries - 1:
            raise
        time.sleep(backoff_delay * (2 ** attempt))
```

### 2. Fallback Mechanisms
```python
# LLM fallback to regex classification
try:
    intent = llm_client.classify(message)
except LLMProviderError:
    intent = regex_classifier.classify(message)

# External API fallback to cached data
try:
    data = external_api.fetch_data()
except ProviderError:
    data = cache.get_cached_data()
```

### 3. Circuit Breaker Pattern
```python
class CircuitBreaker:
    def __init__(self, failure_threshold=5, timeout=60):
        self.failure_threshold = failure_threshold
        self.timeout = timeout
        self.failure_count = 0
        self.last_failure_time = None
        self.state = "CLOSED"  # CLOSED, OPEN, HALF_OPEN
```

## Error Monitoring

### Key Metrics
- Error rate by endpoint
- Error rate by error type
- Response time for error cases
- External service availability

### Alerting
- High error rates (>5%)
- External service failures
- Database connectivity issues
- LLM service timeouts

## Testing Error Handling

### Unit Tests
```python
def test_not_found_error():
    with pytest.raises(NotFoundError) as exc_info:
        user_service.get_user("nonexistent")
    
    assert exc_info.value.message == "User not found"
    assert exc_info.value.resource_type == "User"
```

### Integration Tests
```python
def test_chat_endpoint_error_handling():
    response = client.post("/api/chat/", json={"message": ""})
    assert response.status_code == 422
    assert "validation" in response.json()["error"]["type"].lower()
```

### Error Simulation
```python
# Mock external service failures
@patch('yfinance.Ticker')
def test_yahoo_finance_error(mock_ticker):
    mock_ticker.side_effect = Exception("Network error")
    
    response = client.get("/api/fetch/price/INVALID")
    assert response.status_code == 502
```

## Best Practices

### 1. Error Message Guidelines
- **Clear and actionable** - Tell users what went wrong and how to fix it
- **Avoid technical jargon** - Use user-friendly language
- **Include context** - Specify which resource or operation failed
- **Consistent format** - Follow the standardized error response model

### 2. Logging Best Practices
- **Include request IDs** - For correlation and debugging
- **Log at appropriate levels** - Don't log everything as ERROR
- **Include relevant context** - User ID, ticker, operation type
- **Avoid sensitive data** - Don't log passwords or tokens

### 3. Exception Handling Guidelines
- **Fail fast** - Validate inputs early
- **Use specific exceptions** - Don't use generic Exception
- **Include context** - Provide relevant details in error messages
- **Handle gracefully** - Provide fallbacks where possible

## Error Response Examples

### Validation Error
```json
{
  "error": {
    "type": "ValidationError",
    "message": "Invalid ticker symbol format",
    "timestamp": "2024-12-19T15:30:00Z",
    "status_code": 400,
    "details": {
      "field": "ticker",
      "constraint": "Must be 1-5 uppercase letters"
    }
  },
  "request_id": "req_44444"
}
```

### Provider Error
```json
{
  "error": {
    "type": "ProviderError",
    "message": "External provider error: NewsAPI service unavailable",
    "timestamp": "2024-12-19T15:30:00Z",
    "status_code": 502,
    "details": {
      "provider": "NewsAPI",
      "retry_after": 300
    }
  },
  "request_id": "req_55555"
}
```

### Rate Limit Error
```json
{
  "error": {
    "type": "RateLimitError",
    "message": "Too many requests",
    "timestamp": "2024-12-19T15:30:00Z",
    "status_code": 429,
    "details": {
      "retry_after_seconds": 60,
      "limit": "100 requests per minute"
    }
  },
  "request_id": "req_66666"
}
```
