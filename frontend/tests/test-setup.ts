import { test as base, expect } from '@playwright/test';

// Test data fixtures
export const TEST_FIXTURES = {
  portfolio: {
    user_id: 'test_user',
    equity: 100000.0,
    holdings: {
      'AAPL': {
        ticker: 'AAPL',
        shares: 100,
        entry_price: 150.0,
        current_price: 155.0,
        highest_close: 160.0,
        unrealized_pnl: 500.0,
        unrealized_pnl_percent: 3.33
      },
      'TSLA': {
        ticker: 'TSLA',
        shares: 50,
        entry_price: 200.0,
        current_price: 190.0,
        highest_close: 210.0,
        unrealized_pnl: -500.0,
        unrealized_pnl_percent: -2.5
      }
    },
    watchlist: ['NVDA', 'GOOGL', 'MSFT'],
    risk_per_trade_bps: 200,
    max_positions: 10
  },
  
  stockPrice: {
    ticker: 'AAPL',
    current_price: 155.0,
    change: 2.5,
    change_percent: 1.64,
    volume: 50000000,
    open: 152.5,
    high: 156.0,
    low: 151.0,
    close: 155.0
  },
  
  news: {
    articles: [
      {
        title: 'Apple Reports Strong Q4 Earnings',
        url: 'https://example.com/apple-earnings',
        source: 'Financial News',
        published_at: '2024-01-15T10:00:00Z',
        description: 'Apple Inc. reported better-than-expected earnings for Q4 2024.'
      },
      {
        title: 'Tech Stocks Rally on Market Optimism',
        url: 'https://example.com/tech-rally',
        source: 'Market Watch',
        published_at: '2024-01-15T09:30:00Z',
        description: 'Technology stocks led market gains as investors showed renewed optimism.'
      }
    ]
  },
  
  shortlist: {
    as_of: '2024-01-15T00:00:00Z',
    universe: 'SP500',
    method: 'composite_score',
    shortlist_n: 5,
    shortlist: [
      {
        ticker: 'NVDA',
        sector: 'Technology',
        scores: {
          quality: 8.5,
          value: 7.2,
          momentum: 9.1,
          lowvol: 6.8,
          composite: 8.2
        },
        technicals: {
          rsi14: 65.2,
          sma50: 420.5,
          sma200: 380.2,
          bb_low: 400.0,
          bb_mid: 425.0,
          bb_up: 450.0,
          mean_reversion_long: false,
          mean_reversion_short: true
        }
      },
      {
        ticker: 'GOOGL',
        sector: 'Technology',
        scores: {
          quality: 9.1,
          value: 6.8,
          momentum: 7.5,
          lowvol: 8.2,
          composite: 7.9
        },
        technicals: {
          rsi14: 58.7,
          sma50: 142.3,
          sma200: 135.8,
          bb_low: 138.0,
          bb_mid: 145.0,
          bb_up: 152.0,
          mean_reversion_long: true,
          mean_reversion_short: false
        }
      }
    ]
  },
  
  portfolioRecommendations: {
    buy_recommendations: [
      {
        ticker: 'NVDA',
        quantity: 10,
        price: 420.0,
        reasoning: 'Strong momentum and quality scores, undervalued relative to growth prospects'
      }
    ],
    sell_recommendations: [
      {
        ticker: 'TSLA',
        quantity: 25,
        price: 190.0,
        reasoning: 'High volatility and overvaluation concerns, consider reducing position size'
      }
    ],
    add_recommendations: [
      {
        ticker: 'GOOGL',
        quantity: 5,
        price: 145.0,
        reasoning: 'Strong fundamentals and reasonable valuation, good addition to portfolio'
      }
    ]
  }
};

// Mock API responses
export const MOCK_API_RESPONSES = {
  chat: {
    stockRecommendation: {
      answer: "Based on current analysis, NVDA shows strong momentum with a composite score of 8.2. The stock is trading at $420 with positive technical indicators. I recommend considering NVDA for your portfolio.",
      intent: {
        category: "STOCK_RECOMMENDATION",
        tickers: ["NVDA"],
        confidence: 0.95
      },
      route_hint: "/recommend/stock/NVDA",
      facts: "Stock recommendation for NVDA: Strong momentum and quality scores, undervalued relative to growth prospects",
      request_id: "test-request-001",
      latency_ms: 1500
    },
    
    portfolioRecommendation: {
      answer: "Based on your current portfolio, I recommend buying NVDA (10 shares at $420) for growth exposure, selling some TSLA (25 shares at $190) to reduce volatility, and adding GOOGL (5 shares at $145) for diversification.",
      intent: {
        category: "PORTFOLIO_RECOMMENDATION",
        user_id: "test_user",
        confidence: 0.92
      },
      route_hint: "/recommend/portfolio",
      facts: "Portfolio recommendation for user test_user: Buy NVDA for growth, sell TSLA for volatility reduction, add GOOGL for diversification",
      request_id: "test-request-002",
      latency_ms: 2000
    },
    
    shortlist: {
      answer: "Here are my top stock picks based on composite scoring: 1) NVDA (8.2/10) - Strong momentum and quality, 2) GOOGL (7.9/10) - Excellent fundamentals with reasonable valuation.",
      intent: {
        category: "SHORTLIST",
        confidence: 0.88
      },
      route_hint: "/recommend/shortlist",
      facts: "Shortlist recommendations: NVDA (8.2/10), GOOGL (7.9/10), MSFT (7.5/10), AAPL (7.3/10), AMZN (7.1/10)",
      request_id: "test-request-003",
      latency_ms: 1800
    },
    
    fetchNews: {
      answer: "Here's the latest news about inflation: The Federal Reserve's latest comments suggest continued monitoring of inflation trends. Key developments include updated CPI data and market reactions to monetary policy signals.",
      intent: {
        category: "FETCH_NEWS",
        query: "inflation",
        confidence: 0.90
      },
      route_hint: "/fetch/news",
      facts: "Latest news about 'inflation': Federal Reserve inflation monitoring; Updated CPI data; Market reactions to monetary policy",
      request_id: "test-request-004",
      latency_ms: 1200
    },
    
    fetchNewsTicker: {
      answer: "Here's the latest news about TSLA: Tesla reported strong delivery numbers for Q4, with production ramping up at new facilities. The stock responded positively to the news, showing continued investor confidence in the company's growth trajectory.",
      intent: {
        category: "FETCH_NEWS_TICKER",
        tickers: ["TSLA"],
        confidence: 0.93
      },
      route_hint: "/fetch/news/TSLA",
      facts: "Latest news about TSLA: Strong Q4 delivery numbers; Production ramp at new facilities; Positive stock response",
      request_id: "test-request-005",
      latency_ms: 1400
    },
    
    fetchStockPrice: {
      answer: "AAPL is currently trading at $155.00, up $2.50 (1.64%) from the previous close. Volume is 50M shares. The stock opened at $152.50 and reached a high of $156.00 during the session.",
      intent: {
        category: "FETCH_STOCK_PRICE",
        tickers: ["AAPL"],
        confidence: 0.96
      },
      route_hint: "/fetch/price/AAPL",
      facts: "Stock price for AAPL: Current price: $155.00, Change: +2.50 (1.64%), Volume: 50,000,000",
      request_id: "test-request-006",
      latency_ms: 800
    },
    
    userPortfolio: {
      answer: "Your portfolio shows a total value of $47,500 with unrealized P&L of $0. You have 2 positions: AAPL (100 shares at $155.00) and TSLA (50 shares at $190.00). Your watchlist includes NVDA, GOOGL, and MSFT.",
      intent: {
        category: "USER_PORTFOLIO",
        user_id: "test_user",
        confidence: 0.94
      },
      route_hint: "/test_user/portfolio",
      facts: "Portfolio for user test_user: Total equity: $100,000.00, Positions: 2, Top holdings: AAPL: 100 shares @ $155.00; TSLA: 50 shares @ $190.00",
      request_id: "test-request-007",
      latency_ms: 1000
    },
    
    error: {
      answer: "I'm sorry, I didn't understand your request. Could you please rephrase your question about stocks, portfolio, or market information?",
      intent: {
        category: "UNKNOWN",
        confidence: 0.3
      },
      route_hint: null,
      facts: "No specific facts available",
      request_id: "test-request-error",
      latency_ms: 500
    }
  }
};

// Helper function to setup API mocking
export async function setupApiMocking(page: any, mockResponses: any) {
  // This would be used to mock API responses in tests
  // For now, we'll rely on the actual backend being available
  console.log('API mocking setup - using real backend for integration tests');
}

// Helper function to wait for API response
export async function waitForApiResponse(page: any, timeout = 30000) {
  // Wait for any loading indicators to disappear
  await page.waitForSelector('[data-testid="send-button"]:not([disabled])', { timeout });
  
  // Wait a bit more for any async operations
  await page.waitForTimeout(1000);
}

// Export test utilities
export { expect };
