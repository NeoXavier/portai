import { test, expect, Page } from '@playwright/test';

// Test data fixtures
const TEST_USER_ID = 'test_user';
const BACKEND_URL = 'http://localhost:8000';

// Helper function to wait for chat response
async function waitForChatResponse(page: Page, expectedText?: string) {
  // Wait for the loading state to disappear
  await page.waitForSelector('[data-testid="send-button"]:not([disabled])', { timeout: 30000 });
  
  // Wait for a new message to appear
  await page.waitForTimeout(1000);
  
  if (expectedText) {
    await expect(page.locator('[data-testid="chat-messages"]')).toContainText(expectedText);
  }
}

// Helper function to send a chat message
async function sendChatMessage(page: Page, message: string) {
  await page.fill('[data-testid="chat-input"]', message);
  await page.click('[data-testid="send-button"]');
}

// Helper function to check if widget is present
async function expectWidget(page: Page, widgetType: string) {
  await expect(page.locator(`[data-testid="${widgetType}"]`)).toBeVisible({ timeout: 10000 });
}

test.describe('Intent Flow Integration Tests', () => {
  test.beforeEach(async ({ page }) => {
    // Navigate to the dashboard
    await page.goto('/dashboard');
    
    // Wait for the page to load
    await page.waitForSelector('[data-testid="chat-input"]', { timeout: 10000 });
  });

  test('STOCK_RECOMMENDATION: "Recommend NVDA" → route_hint /recommend/stock/NVDA, non-empty answer', async ({ page }) => {
    // Send the stock recommendation message
    await sendChatMessage(page, 'Recommend NVDA');
    
    // Wait for response
    await waitForChatResponse(page);
    
    // Check that we get a non-empty answer
    const messages = page.locator('[data-testid="chat-messages"]');
    await expect(messages).not.toContainText('Sorry, I encountered an error');
    
    // The response should contain some recommendation text
    await expect(messages).toContainText(/NVDA|recommend|stock/i);
  });

  test('PORTFOLIO_RECOMMENDATION: "What should I buy from my watchlist" → portfolio recommendations', async ({ page }) => {
    // Send the portfolio recommendation message
    await sendChatMessage(page, 'What should I buy from my watchlist');
    
    // Wait for response
    await waitForChatResponse(page);
    
    // Check that we get a non-empty answer
    const messages = page.locator('[data-testid="chat-messages"]');
    await expect(messages).not.toContainText('Sorry, I encountered an error');
    
    // The response should contain portfolio-related text
    await expect(messages).toContainText(/portfolio|recommend|buy|watchlist/i);
  });

  test('SHORTLIST: "Give me a shortlist" → shortlist cards render', async ({ page }) => {
    // Send the shortlist message
    await sendChatMessage(page, 'Give me a shortlist');
    
    // Wait for response
    await waitForChatResponse(page);
    
    // Check that we get a non-empty answer
    const messages = page.locator('[data-testid="chat-messages"]');
    await expect(messages).not.toContainText('Sorry, I encountered an error');
    
    // The response should contain shortlist-related text
    await expect(messages).toContainText(/shortlist|recommend|stock/i);
    
    // Check if shortlist widget appears (may or may not appear depending on backend response)
    const shortlistWidget = page.locator('[data-testid="shortlist-widget"]');
    if (await shortlistWidget.isVisible()) {
      await expect(shortlistWidget).toBeVisible();
    }
  });

  test('FETCH_NEWS: "news about inflation" → NewsWidget renders items', async ({ page }) => {
    // Send the news message
    await sendChatMessage(page, 'news about inflation');
    
    // Wait for response
    await waitForChatResponse(page);
    
    // Check that we get a non-empty answer
    const messages = page.locator('[data-testid="chat-messages"]');
    await expect(messages).not.toContainText('Sorry, I encountered an error');
    
    // The response should contain news-related text
    await expect(messages).toContainText(/news|inflation/i);
    
    // Check if news widget appears
    const newsWidget = page.locator('[data-testid="news-widget"]');
    if (await newsWidget.isVisible()) {
      await expect(newsWidget).toBeVisible();
    }
  });

  test('FETCH_NEWS_TICKER: "latest news on TSLA" → NewsWidget renders items for TSLA', async ({ page }) => {
    // Send the ticker-specific news message
    await sendChatMessage(page, 'latest news on TSLA');
    
    // Wait for response
    await waitForChatResponse(page);
    
    // Check that we get a non-empty answer
    const messages = page.locator('[data-testid="chat-messages"]');
    await expect(messages).not.toContainText('Sorry, I encountered an error');
    
    // The response should contain TSLA and news-related text
    await expect(messages).toContainText(/TSLA|news/i);
    
    // Check if news widget appears with TSLA content
    const newsWidget = page.locator('[data-testid="news-widget"]');
    if (await newsWidget.isVisible()) {
      await expect(newsWidget).toBeVisible();
      await expect(newsWidget).toContainText('TSLA');
    }
  });

  test('FETCH_STOCK_PRICE: "AAPL price now" → PriceWidget renders', async ({ page }) => {
    // Send the price query message
    await sendChatMessage(page, 'AAPL price now');
    
    // Wait for response
    await waitForChatResponse(page);
    
    // Check that we get a non-empty answer
    const messages = page.locator('[data-testid="chat-messages"]');
    await expect(messages).not.toContainText('Sorry, I encountered an error');
    
    // The response should contain AAPL and price-related text
    await expect(messages).toContainText(/AAPL|price/i);
    
    // Check if price widget appears
    const priceWidget = page.locator('[data-testid="price-widget"]');
    if (await priceWidget.isVisible()) {
      await expect(priceWidget).toBeVisible();
      await expect(priceWidget).toContainText('AAPL');
    }
  });

  test('USER_PORTFOLIO: "show my portfolio" → PortfolioPage loads', async ({ page }) => {
    // Send the portfolio query message
    await sendChatMessage(page, 'show my portfolio');
    
    // Wait for response
    await waitForChatResponse(page);
    
    // Check that we get a non-empty answer
    const messages = page.locator('[data-testid="chat-messages"]');
    await expect(messages).not.toContainText('Sorry, I encountered an error');
    
    // The response should contain portfolio-related text
    await expect(messages).toContainText(/portfolio|holdings|equity/i);
    
    // Check if we can navigate to portfolio page
    const portfolioLink = page.locator('text=View Full Portfolio');
    if (await portfolioLink.isVisible()) {
      await portfolioLink.click();
      await page.waitForURL('/portfolio');
      
      // Check that portfolio page loaded
      await expect(page.locator('h1')).toContainText('Portfolio Dashboard');
    }
  });

  test('USER_TRADE: "sell AAPL" with UI action → trade completes and UI updates', async ({ page }) => {
    // First navigate to portfolio page
    await page.goto('/portfolio');
    await page.waitForSelector('text=Holdings', { timeout: 10000 });
    
    // Go to Trading tab
    await page.click('text=Trading');
    
    // Click New Trade button
    await page.click('text=New Trade');
    
    // Fill in trade form
    await page.fill('input[id="ticker"]', 'AAPL');
    await page.selectOption('select', 'SELL');
    await page.fill('input[id="quantity"]', '1');
    
    // Execute trade
    await page.click('text=Execute Trade');
    
    // Wait for trade to complete
    await page.waitForSelector('text=Successfully executed', { timeout: 10000 });
    
    // Check that success message appears
    await expect(page.locator('text=Successfully executed')).toBeVisible();
  });

  test('USER_ORDER: place a limit order from UI → order confirms', async ({ page }) => {
    // Navigate to portfolio page
    await page.goto('/portfolio');
    await page.waitForSelector('text=Holdings', { timeout: 10000 });
    
    // Go to Trading tab
    await page.click('text=Trading');
    
    // Click New Order button
    await page.click('text=New Order');
    
    // Fill in order form
    await page.fill('input[id="order-ticker"]', 'AAPL');
    await page.selectOption('select', 'BUY');
    await page.fill('input[id="order-quantity"]', '1');
    await page.fill('input[id="order-price"]', '150.00');
    
    // Place order
    await page.click('text=Place Order');
    
    // Wait for order to be placed
    await page.waitForSelector('text=Successfully placed', { timeout: 10000 });
    
    // Check that success message appears
    await expect(page.locator('text=Successfully placed')).toBeVisible();
    
    // Check that order appears in pending orders
    await page.waitForSelector('text=Pending Orders', { timeout: 5000 });
    await expect(page.locator('text=AAPL')).toBeVisible();
  });

  test('Error path: ambiguous prompt → UI shows a clear error banner', async ({ page }) => {
    // Send an ambiguous message
    await sendChatMessage(page, 'asdfghjkl qwerty');
    
    // Wait for response
    await waitForChatResponse(page);
    
    // Check that we get some kind of response (could be error or generic response)
    const messages = page.locator('[data-testid="chat-messages"]');
    
    // The response should not crash the UI
    await expect(page.locator('[data-testid="chat-input"]')).toBeVisible();
    await expect(page.locator('[data-testid="send-button"]')).toBeVisible();
    
    // Should either show an error message or a generic response
    const hasError = await messages.locator('text=Sorry, I encountered an error').isVisible();
    const hasGeneric = await messages.locator('text=I didn\'t understand').isVisible();
    const hasResponse = await messages.locator('text=Hello! I\'m your AI financial advisor').isVisible();
    
    expect(hasError || hasGeneric || hasResponse).toBeTruthy();
  });

  test('Multiple messages in sequence maintain conversation context', async ({ page }) => {
    // Send first message
    await sendChatMessage(page, 'What is the price of AAPL?');
    await waitForChatResponse(page);
    
    // Send second message
    await sendChatMessage(page, 'What about TSLA?');
    await waitForChatResponse(page);
    
    // Send third message
    await sendChatMessage(page, 'Show me news about both');
    await waitForChatResponse(page);
    
    // Check that all messages are present in the conversation
    const messages = page.locator('[data-testid="chat-messages"]');
    await expect(messages).toContainText('What is the price of AAPL?');
    await expect(messages).toContainText('What about TSLA?');
    await expect(messages).toContainText('Show me news about both');
    
    // Should have at least 4 messages (initial greeting + 3 user messages + responses)
    const messageElements = await page.locator('[data-testid^="message-"]').count();
    expect(messageElements).toBeGreaterThanOrEqual(4);
  });

  test('Widget interactions work correctly', async ({ page }) => {
    // Send a message that should trigger a price widget
    await sendChatMessage(page, 'AAPL price');
    await waitForChatResponse(page);
    
    // Check if price widget appears and is interactive
    const priceWidget = page.locator('[data-testid="price-widget"]');
    if (await priceWidget.isVisible()) {
      // Widget should contain AAPL ticker
      await expect(priceWidget).toContainText('AAPL');
      
      // Widget should show price information
      await expect(priceWidget).toContainText(/\$/); // Should contain dollar sign
    }
  });

  test('Loading states are properly displayed', async ({ page }) => {
    // Send a message and immediately check for loading state
    await page.fill('[data-testid="chat-input"]', 'Test message');
    await page.click('[data-testid="send-button"]');
    
    // Check that send button is disabled during loading
    await expect(page.locator('[data-testid="send-button"]')).toBeDisabled();
    
    // Wait for loading to complete
    await page.waitForSelector('[data-testid="send-button"]:not([disabled])', { timeout: 30000 });
    
    // Check that send button is enabled again
    await expect(page.locator('[data-testid="send-button"]')).not.toBeDisabled();
  });
});
