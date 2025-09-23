// routeHandler.ts - Route hint handler for chat responses
/**
 * Route Handler for Chat Responses
 * 
 * Maps route_hint from chat API responses to appropriate component actions
 */

import { ChatResponse } from './api';

export interface RouteHandlerContext {
  showPriceWidget: (ticker: string, facts?: string) => void;
  showNews: (facts?: string) => void;
  showShortlist: (facts?: string) => void;
  showStockRecommendation: (ticker: string, facts?: string) => void;
  showPortfolioRecommendation: (facts?: string) => void;
  refreshPortfolio: (userId: string) => void;
  executeTrade: (userId: string, ticker: string, action: string) => void;
  placeOrder: (userId: string, orderData: any) => void;
}

export class RouteHandler {
  private context: RouteHandlerContext;

  constructor(context: RouteHandlerContext) {
    this.context = context;
  }

  /**
   * Handle route hint from chat response
   */
  handleRouteHint(response: ChatResponse): void {
    const { route_hint, intent, facts } = response;

    if (!route_hint) {
      console.warn('No route hint provided in chat response');
      return;
    }

    console.log(`Handling route hint: ${route_hint}`);

    try {
      // Parse route hint to determine action
      if (route_hint.includes('/fetch/price/')) {
        this.handlePriceRequest(route_hint, facts);
      } else if (route_hint.includes('/fetch/news/')) {
        this.handleNewsRequest(route_hint, facts);
      } else if (route_hint.includes('/recommend/shortlist')) {
        this.handleShortlistRequest(facts);
      } else if (route_hint.includes('/recommend/stock/')) {
        this.handleStockRecommendation(route_hint, facts);
      } else if (route_hint.includes('/recommend/portfolio')) {
        this.handlePortfolioRecommendation(facts);
      } else if (route_hint.includes('/users/') && route_hint.includes('/portfolio')) {
        this.handlePortfolioRequest(route_hint, intent);
      } else if (route_hint.includes('/users/') && route_hint.includes('/trade')) {
        this.handleTradeRequest(route_hint, intent);
      } else if (route_hint.includes('/users/') && route_hint.includes('/orders')) {
        this.handleOrderRequest(route_hint, intent);
      } else {
        console.log(`No specific handler for route hint: ${route_hint}`);
      }
    } catch (error) {
      console.error('Error handling route hint:', error);
    }
  }

  private handlePriceRequest(route_hint: string, facts?: string): void {
    // Extract ticker from route hint: /api/fetch/price/AAPL -> AAPL
    const ticker = this.extractTickerFromRoute(route_hint);
    if (ticker) {
      this.context.showPriceWidget(ticker, facts);
    }
  }

  private handleNewsRequest(route_hint: string, facts?: string): void {
    if (route_hint.includes('/fetch/news/')) {
      // Company-specific news: /api/fetch/news/AAPL
      const ticker = this.extractTickerFromRoute(route_hint);
      if (ticker) {
        this.context.showNews(ticker, facts);
      }
    } else {
      // General news: /api/fetch/news
      this.context.showNews(undefined, facts);
    }
  }

  private handleShortlistRequest(facts?: string): void {
    this.context.showShortlist(facts);
  }

  private handleStockRecommendation(route_hint: string, facts?: string): void {
    const ticker = this.extractTickerFromRoute(route_hint);
    if (ticker) {
      this.context.showStockRecommendation(ticker, facts);
    }
  }

  private handlePortfolioRecommendation(facts?: string): void {
    this.context.showPortfolioRecommendation(facts);
  }

  private handlePortfolioRequest(route_hint: string, intent: any): void {
    const userId = intent.user_id || this.extractUserIdFromRoute(route_hint);
    if (userId) {
      this.context.refreshPortfolio(userId);
    }
  }

  private handleTradeRequest(route_hint: string, intent: any): void {
    const userId = intent.user_id || this.extractUserIdFromRoute(route_hint);
    const ticker = intent.tickers?.[0];
    const action = intent.trade_action;

    if (userId && ticker && action) {
      this.context.executeTrade(userId, ticker, action);
    }
  }

  private handleOrderRequest(route_hint: string, intent: any): void {
    const userId = intent.user_id || this.extractUserIdFromRoute(route_hint);
    
    if (userId && intent.tickers?.[0] && intent.trade_action && intent.quantity && intent.price) {
      const orderData = {
        ticker: intent.tickers[0],
        side: intent.trade_action,
        quantity: intent.quantity,
        price: intent.price,
        order_type: 'limit'
      };
      this.context.placeOrder(userId, orderData);
    }
  }

  private extractTickerFromRoute(route_hint: string): string | null {
    // Extract ticker from routes like /api/fetch/price/AAPL or /api/recommend/stock/AAPL
    const parts = route_hint.split('/');
    const lastPart = parts[parts.length - 1];
    
    // Check if last part looks like a ticker (2-5 uppercase letters)
    if (/^[A-Z]{2,5}$/.test(lastPart)) {
      return lastPart;
    }
    
    return null;
  }

  private extractUserIdFromRoute(route_hint: string): string | null {
    // Extract user ID from routes like /api/users/test_user/portfolio
    const match = route_hint.match(/\/users\/([^\/]+)\//);
    return match ? match[1] : null;
  }
}

// Helper function to create route handler with default context
export const createRouteHandler = (context: Partial<RouteHandlerContext>): RouteHandler => {
  const defaultContext: RouteHandlerContext = {
    showPriceWidget: (ticker, facts) => console.log(`Show price for ${ticker}:`, facts),
    showNews: (facts) => console.log('Show news:', facts),
    showShortlist: (facts) => console.log('Show shortlist:', facts),
    showStockRecommendation: (ticker, facts) => console.log(`Show stock recommendation for ${ticker}:`, facts),
    showPortfolioRecommendation: (facts) => console.log('Show portfolio recommendation:', facts),
    refreshPortfolio: (userId) => console.log(`Refresh portfolio for ${userId}`),
    executeTrade: (userId, ticker, action) => console.log(`Execute trade: ${action} ${ticker} for ${userId}`),
    placeOrder: (userId, orderData) => console.log(`Place order for ${userId}:`, orderData),
    ...context
  };

  return new RouteHandler(defaultContext);
};
