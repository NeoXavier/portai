# Frontend Integration Tests for Intent Flows

This directory contains Playwright integration tests for the PortAI frontend application, specifically testing the intent flow functionality implemented in TASK-016 and TASK-017.

## Test Structure

### Test Files

- **`basic-intent-flows.spec.ts`** - Basic UI functionality tests
- **`comprehensive-intent-flows.spec.ts`** - Full intent flow integration tests
- **`intent-flows.spec.ts`** - Detailed intent-specific tests
- **`test-setup.ts`** - Test utilities and fixtures

### Test Categories

#### 1. Basic UI Tests
- Chat interface loading
- Message sending and receiving
- Loading states
- Error handling
- Navigation

#### 2. Intent Flow Tests
- **STOCK_RECOMMENDATION**: "Recommend NVDA" → route_hint /recommend/stock/NVDA
- **PORTFOLIO_RECOMMENDATION**: "What should I buy from my watchlist" → portfolio recommendations
- **SHORTLIST**: "Give me a shortlist" → shortlist cards render
- **FETCH_NEWS**: "news about inflation" → NewsWidget renders items
- **FETCH_NEWS_TICKER**: "latest news on TSLA" → NewsWidget renders items for TSLA
- **FETCH_STOCK_PRICE**: "AAPL price now" → PriceWidget renders
- **USER_PORTFOLIO**: "show my portfolio" → PortfolioPage loads
- **USER_TRADE**: "sell AAPL" with UI action → trade completes and UI updates
- **USER_ORDER**: place a limit order from UI → order confirms

#### 3. Error Path Tests
- Ambiguous prompts → clear error messages
- Network failures → graceful error handling
- Invalid inputs → proper validation

## Running Tests

### Prerequisites

1. **Backend Server**: Ensure the backend server is running on `http://localhost:8000`
2. **Frontend Server**: The tests will automatically start the frontend dev server
3. **Dependencies**: Install Playwright browsers

```bash
# Install dependencies
npm install

# Install Playwright browsers
npx playwright install

# Start backend server (in separate terminal)
cd ../backend
python -m uvicorn backend.app.main:app --port 8000
```

### Test Commands

```bash
# Run all tests
npm test

# Run tests with UI
npm run test:ui

# Run tests in headed mode (see browser)
npm run test:headed

# Debug tests
npm run test:debug

# Run specific test file
npx playwright test comprehensive-intent-flows.spec.ts

# Run tests in specific browser
npx playwright test --project=chromium
```

### Test Configuration

The tests are configured in `playwright.config.ts`:

- **Base URL**: `http://localhost:5173` (frontend dev server)
- **Browsers**: Chromium, Firefox, WebKit
- **Mobile Testing**: Mobile Chrome and Safari
- **Auto-start**: Frontend dev server starts automatically
- **Timeout**: 30 seconds for API responses (LLM processing)

## Test Data Attributes

The tests use `data-testid` attributes for stable element selection:

- `data-testid="chat-input"` - Chat input field
- `data-testid="send-button"` - Send message button
- `data-testid="chat-messages"` - Chat messages container
- `data-testid="message-{id}"` - Individual message elements
- `data-testid="price-widget"` - Price widget component
- `data-testid="news-widget"` - News widget component
- `data-testid="shortlist-widget"` - Shortlist widget component

## Test Scenarios

### Happy Path Tests

1. **Stock Recommendation Flow**
   - User asks for stock recommendation
   - System responds with recommendation
   - Optional: Price widget appears

2. **Portfolio Recommendation Flow**
   - User asks for portfolio advice
   - System responds with buy/sell recommendations
   - Optional: Recommendation cards appear

3. **News Flow**
   - User asks for news
   - System responds with news summary
   - Optional: News widget appears

4. **Price Query Flow**
   - User asks for stock price
   - System responds with price information
   - Optional: Price widget appears

### Error Path Tests

1. **Ambiguous Input**
   - User sends unclear message
   - System responds with clarification request
   - UI remains functional

2. **Network Errors**
   - Backend unavailable
   - System shows error message
   - UI doesn't crash

## Test Fixtures

The tests use mock data fixtures defined in `test-setup.ts`:

- Portfolio data for test user
- Stock price data
- News articles
- Shortlist recommendations
- Portfolio recommendations

## Debugging Tests

### Common Issues

1. **Timeout Errors**
   - Increase timeout in test configuration
   - Check backend server is running
   - Verify LLM service is available

2. **Element Not Found**
   - Check `data-testid` attributes are present
   - Verify component is rendered
   - Wait for async operations to complete

3. **Backend Errors**
   - Check backend logs
   - Verify API endpoints are working
   - Test with manual API calls

### Debug Commands

```bash
# Run with debug mode
npx playwright test --debug

# Run specific test with debug
npx playwright test comprehensive-intent-flows.spec.ts --debug

# Show test results in browser
npx playwright show-report
```

## Test Results

Tests generate HTML reports in the `playwright-report` directory:

- Test results and failures
- Screenshots of failures
- Video recordings
- Trace files for debugging

## Continuous Integration

For CI/CD integration, use:

```bash
# Install dependencies and browsers
npm ci
npx playwright install --with-deps

# Run tests
npm test
```

## Maintenance

### Adding New Tests

1. Create new test file in `tests/` directory
2. Use existing `data-testid` attributes
3. Follow naming convention: `{feature}-{type}.spec.ts`
4. Add test description and acceptance criteria

### Updating Test Data

1. Update fixtures in `test-setup.ts`
2. Ensure mock data matches backend schemas
3. Update test expectations accordingly

### Component Updates

1. Add `data-testid` attributes to new components
2. Update existing tests if component structure changes
3. Maintain backward compatibility where possible
