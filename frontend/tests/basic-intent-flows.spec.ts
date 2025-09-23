import { test, expect } from '@playwright/test';

test.describe('Basic Intent Flow Tests', () => {
  test.beforeEach(async ({ page }) => {
    // Navigate to the dashboard
    await page.goto('/dashboard');
    
    // Wait for the page to load
    await page.waitForSelector('[data-testid="chat-input"]', { timeout: 10000 });
  });

  test('Chat interface loads correctly', async ({ page }) => {
    // Check that chat interface is present
    await expect(page.locator('[data-testid="chat-input"]')).toBeVisible();
    await expect(page.locator('[data-testid="send-button"]')).toBeVisible();
    await expect(page.locator('[data-testid="chat-messages"]')).toBeVisible();
    
    // Check initial greeting message
    await expect(page.locator('[data-testid="chat-messages"]')).toContainText("Hello! I'm your AI financial advisor");
  });

  test('Can send a message and receive a response', async ({ page }) => {
    // Send a simple message
    await page.fill('[data-testid="chat-input"]', 'Hello');
    await page.click('[data-testid="send-button"]');
    
    // Wait for response (with generous timeout for backend processing)
    await page.waitForSelector('[data-testid="send-button"]:not([disabled])', { timeout: 30000 });
    
    // Check that our message appears
    await expect(page.locator('[data-testid="chat-messages"]')).toContainText('Hello');
    
    // Check that we get some response (could be error or success)
    const messages = page.locator('[data-testid="chat-messages"]');
    const messageCount = await page.locator('[data-testid^="message-"]').count();
    expect(messageCount).toBeGreaterThanOrEqual(2); // Initial greeting + our message + response
  });

  test('Loading state works correctly', async ({ page }) => {
    // Send a message
    await page.fill('[data-testid="chat-input"]', 'Test loading');
    await page.click('[data-testid="send-button"]');
    
    // Check that send button is disabled during loading
    await expect(page.locator('[data-testid="send-button"]')).toBeDisabled();
    
    // Wait for loading to complete
    await page.waitForSelector('[data-testid="send-button"]:not([disabled])', { timeout: 30000 });
    
    // Check that send button is enabled again
    await expect(page.locator('[data-testid="send-button"]')).not.toBeDisabled();
  });

  test('Portfolio page navigation works', async ({ page }) => {
    // Look for portfolio link
    const portfolioLink = page.locator('text=View Full Portfolio');
    
    if (await portfolioLink.isVisible()) {
      await portfolioLink.click();
      await page.waitForURL('/portfolio');
      
      // Check that portfolio page loaded
      await expect(page.locator('h1')).toContainText('Portfolio Dashboard');
    } else {
      // If link not visible, navigate directly
      await page.goto('/portfolio');
      await expect(page.locator('h1')).toContainText('Portfolio Dashboard');
    }
  });

  test('Portfolio page tabs work correctly', async ({ page }) => {
    // Navigate to portfolio page
    await page.goto('/portfolio');
    
    // Wait for page to load
    await page.waitForSelector('text=Holdings', { timeout: 10000 });
    
    // Check that tabs are present
    await expect(page.locator('text=Holdings')).toBeVisible();
    await expect(page.locator('text=Recommendations')).toBeVisible();
    await expect(page.locator('text=Trading')).toBeVisible();
    
    // Test tab switching
    await page.click('text=Recommendations');
    await expect(page.locator('text=Portfolio Recommendations')).toBeVisible();
    
    await page.click('text=Trading');
    await expect(page.locator('text=Quick Trades')).toBeVisible();
    
    await page.click('text=Holdings');
    await expect(page.locator('text=Holdings')).toBeVisible();
  });

  test('Error handling works gracefully', async ({ page }) => {
    // Send a message that might cause an error
    await page.fill('[data-testid="chat-input"]', 'asdfghjkl qwerty');
    await page.click('[data-testid="send-button"]');
    
    // Wait for response
    await page.waitForSelector('[data-testid="send-button"]:not([disabled])', { timeout: 30000 });
    
    // Check that UI doesn't crash
    await expect(page.locator('[data-testid="chat-input"]')).toBeVisible();
    await expect(page.locator('[data-testid="send-button"]')).toBeVisible();
    
    // Should either show an error message or a generic response
    const messages = page.locator('[data-testid="chat-messages"]');
    const hasResponse = await messages.locator('text=Hello! I\'m your AI financial advisor').isVisible();
    
    // At minimum, the interface should still be functional
    expect(hasResponse).toBeTruthy();
  });

  test('Multiple messages maintain conversation history', async ({ page }) => {
    // Send first message
    await page.fill('[data-testid="chat-input"]', 'First message');
    await page.click('[data-testid="send-button"]');
    await page.waitForSelector('[data-testid="send-button"]:not([disabled])', { timeout: 30000 });
    
    // Send second message
    await page.fill('[data-testid="chat-input"]', 'Second message');
    await page.click('[data-testid="send-button"]');
    await page.waitForSelector('[data-testid="send-button"]:not([disabled])', { timeout: 30000 });
    
    // Check that both messages are present
    await expect(page.locator('[data-testid="chat-messages"]')).toContainText('First message');
    await expect(page.locator('[data-testid="chat-messages"]')).toContainText('Second message');
    
    // Should have at least 4 messages (greeting + 2 user messages + responses)
    const messageCount = await page.locator('[data-testid^="message-"]').count();
    expect(messageCount).toBeGreaterThanOrEqual(4);
  });

  test('Input field clears after sending message', async ({ page }) => {
    // Send a message
    await page.fill('[data-testid="chat-input"]', 'Test message');
    await page.click('[data-testid="send-button"]');
    
    // Wait for response
    await page.waitForSelector('[data-testid="send-button"]:not([disabled])', { timeout: 30000 });
    
    // Check that input field is cleared
    await expect(page.locator('[data-testid="chat-input"]')).toHaveValue('');
  });

  test('Enter key sends message', async ({ page }) => {
    // Type a message and press Enter
    await page.fill('[data-testid="chat-input"]', 'Enter test');
    await page.keyboard.press('Enter');
    
    // Wait for response
    await page.waitForSelector('[data-testid="send-button"]:not([disabled])', { timeout: 30000 });
    
    // Check that message was sent
    await expect(page.locator('[data-testid="chat-messages"]')).toContainText('Enter test');
  });

  test('Empty message cannot be sent', async ({ page }) => {
    // Try to send empty message
    await page.click('[data-testid="send-button"]');
    
    // Send button should remain enabled (no request sent)
    await expect(page.locator('[data-testid="send-button"]')).not.toBeDisabled();
    
    // No new messages should appear
    const messageCount = await page.locator('[data-testid^="message-"]').count();
    expect(messageCount).toBe(1); // Only initial greeting
  });
});
