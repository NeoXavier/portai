// api.ts - Typed API client (SDK) for PortAI backend
/**
 * PortAI Frontend API Client
 * 
 * Provides typed interfaces for all backend endpoints with proper error handling
 * and data transformation. Free of UI code, returns plain objects.
 */

// Base configuration
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

// Shared error shape
export interface ApiError {
  error: string;
  error_type: string;
  details?: Record<string, any>;
  timestamp: string;
}

// Generic API response wrapper
export interface ApiResponse<T> {
  data?: T;
  error?: ApiError;
  success: boolean;
}

// Chat API types
export interface ChatRequest {
  message: string;
  user_context?: {
    user_id?: string;
    [key: string]: any;
  };
}

export interface ChatResponse {
  answer: string;
  intent: {
    category: string;
    confidence: number;
    tickers?: string[];
    user_id?: string;
    trade_action?: string;
    quantity?: number;
    price?: number;
    query?: string;
  };
  route_hint: string;
  facts?: string;
  latency_ms: number;
  timestamp: string;
}

// Price API types
export interface PriceResponse {
  ticker: string;
  current_price: number;
  open_price: number;
  change: number;
  change_percent: number;
  volume: number;
  timestamp: string;
}

// News API types
export interface NewsItem {
  title: string;
  description: string;
  url: string;
  source: string;
  published_at: string;
  sentiment?: 'positive' | 'negative' | 'neutral';
}

export interface NewsResponse {
  items: NewsItem[];
  total: number;
  query?: string;
  ticker?: string;
}

// Recommendation API types
export interface StockRecommendation {
  ticker: string;
  recommendation: string;
  confidence: number;
  reasoning: string;
  target_price?: number;
  current_price: number;
}

export interface PortfolioRecommendation {
  recommendations: Array<{
    ticker: string;
    action: 'buy' | 'sell' | 'hold';
    confidence: number;
    reasoning: string;
  }>;
  portfolio_summary: {
    total_equity: number;
    risk_score: number;
    diversification_score: number;
  };
}

export interface ShortlistResponse {
  as_of: string;
  universe: string;
  method: string;
  shortlist_n: number;
  shortlist: Array<{
    ticker: string;
    sector: string;
    scores: {
      quality: number;
      value: number;
      momentum: number;
      lowvol: number;
      composite: number;
    };
    technicals: {
      rsi14: number;
      sma50: number;
      sma200: number;
      bb_low: number;
      bb_mid: number;
      bb_up: number;
      mean_reversion_long: boolean;
      mean_reversion_short: boolean;
    };
  }>;
}

// User API types
export interface PositionInfo {
  ticker: string;
  shares: number;
  entry_price: number;
  entry_date: string;
  highest_close: number;
  trail_sl?: number;
  current_value?: number;
  unrealized_pnl?: number;
  unrealized_pnl_percent?: number;
}

export interface PortfolioSummary {
  user_id: string;
  total_positions: number;
  total_value: number;
  total_cost: number;
  total_pnl: number;
  total_pnl_percent: number;
  holdings: PositionInfo[];
}

export interface UserContextResponse {
  user_id: string;
  equity: number;
  holdings: PositionInfo[];
  watchlist: string[];
  risk_per_trade_bps: number;
  max_positions: number;
}

export interface UserPortfolio {
  user_id: string;
  equity: number;
  holdings: Record<string, {
    ticker: string;
    shares: number;
    entry_price: number;
    current_price: number;
    highest_close: number;
    unrealized_pnl: number;
    unrealized_pnl_percent: number;
  }>;
  watchlist: string[];
  risk_per_trade_bps: number;
  max_positions: number;
}

export interface TradeRequest {
  user_id: string;
  action: 'buy' | 'sell' | 'close';
  ticker: string;
  quantity: number;
  price?: number;
}

export interface TradeResponse {
  success: boolean;
  trade_id?: string;
  message: string;
  new_position?: {
    ticker: string;
    shares: number;
    average_cost_basis: number;
    total_cost: number;
    current_value: number;
    unrealized_pnl: number;
    unrealized_pnl_percent: number;
  };
}

export interface OrderRequest {
  user_id: string;
  ticker: string;
  side: 'buy' | 'sell';
  quantity: number;
  price: number;
  order_type: 'market' | 'limit';
}

export interface OrderResponse {
  order_id: string;
  status: 'pending' | 'filled' | 'cancelled' | 'rejected';
  message: string;
  fill_price?: number;
  fill_quantity?: number;
}

// Health API types
export interface HealthResponse {
  status: string;
  timestamp: string;
  version?: string;
  details?: Record<string, any>;
}

// API Client class
export class PortAiApiClient {
  private baseUrl: string;

  constructor(baseUrl: string = API_BASE_URL) {
    this.baseUrl = baseUrl.replace(/\/$/, ''); // Remove trailing slash
  }

  private async request<T>(
    endpoint: string,
    options: RequestInit = {}
  ): Promise<ApiResponse<T>> {
    try {
      const url = `${this.baseUrl}${endpoint}`;
      const response = await fetch(url, {
        headers: {
          'Content-Type': 'application/json',
          ...options.headers,
        },
        ...options,
      });

      const data = await response.json();

      if (!response.ok) {
        return {
          success: false,
          error: data as ApiError,
        };
      }

      return {
        success: true,
        data: data as T,
      };
    } catch (error) {
      return {
        success: false,
        error: {
          error: error instanceof Error ? error.message : 'Unknown error',
          error_type: 'network_error',
          timestamp: new Date().toISOString(),
        },
      };
    }
  }

  // Chat endpoints
  async chat(request: ChatRequest): Promise<ApiResponse<ChatResponse>> {
    return this.request<ChatResponse>('/api/chat', {
      method: 'POST',
      body: JSON.stringify(request),
    });
  }

  async classifyIntent(message: string): Promise<ApiResponse<{ intent: any; message: string }>> {
    return this.request('/api/chat/classify', {
      method: 'POST',
      body: JSON.stringify({ message }),
    });
  }

  // Price endpoints
  async getStockPrice(ticker: string): Promise<ApiResponse<PriceResponse>> {
    return this.request<PriceResponse>(`/api/fetch/price/${ticker.toUpperCase()}`);
  }

  // News endpoints
  async getNews(query?: string, limit: number = 10): Promise<ApiResponse<NewsResponse>> {
    const params = new URLSearchParams();
    if (query) params.append('query', query);
    if (limit) params.append('limit', limit.toString());
    
    const queryString = params.toString();
    const endpoint = `/api/fetch/news${queryString ? `?${queryString}` : ''}`;
    
    return this.request<NewsResponse>(endpoint);
  }

  async getCompanyNews(ticker: string, limit: number = 10): Promise<ApiResponse<NewsResponse>> {
    const params = new URLSearchParams();
    if (limit) params.append('limit', limit.toString());
    
    const queryString = params.toString();
    const endpoint = `/api/fetch/news/${ticker.toUpperCase()}${queryString ? `?${queryString}` : ''}`;
    
    return this.request<NewsResponse>(endpoint);
  }

  // Recommendation endpoints
  async getStockRecommendation(ticker: string, userContext?: { user_id: string }): Promise<ApiResponse<StockRecommendation>> {
    const body = userContext ? { user_context: userContext } : undefined;
    
    return this.request<StockRecommendation>(`/api/recommend/stock/${ticker.toUpperCase()}`, {
      method: 'POST',
      body: body ? JSON.stringify(body) : undefined,
    });
  }

  async getPortfolioRecommendation(userContext: { user_id: string }): Promise<ApiResponse<PortfolioRecommendation>> {
    return this.request<PortfolioRecommendation>('/api/recommend/portfolio', {
      method: 'POST',
      body: JSON.stringify({ user_context: userContext }),
    });
  }

  async getShortlist(): Promise<ApiResponse<ShortlistResponse>> {
    return this.request<ShortlistResponse>('/api/recommend/shortlist');
  }

  // User endpoints
  async getUserPortfolio(userId: string): Promise<ApiResponse<PortfolioSummary>> {
    return this.request<PortfolioSummary>(`/api/users/${userId}/portfolio`);
  }

  async getUserContext(userId: string): Promise<ApiResponse<UserContextResponse>> {
    return this.request<UserContextResponse>(`/api/users/${userId}/context`);
  }

  async executeTrade(request: TradeRequest): Promise<ApiResponse<TradeResponse>> {
    return this.request<TradeResponse>(`/api/users/${request.user_id}/trade`, {
      method: 'POST',
      body: JSON.stringify(request),
    });
  }

  async placeOrder(request: OrderRequest): Promise<ApiResponse<OrderResponse>> {
    return this.request<OrderResponse>(`/api/users/${request.user_id}/orders`, {
      method: 'POST',
      body: JSON.stringify(request),
    });
  }

  // Health endpoints
  async getHealth(): Promise<ApiResponse<HealthResponse>> {
    return this.request<HealthResponse>('/healthz');
  }

  async getDataHealth(): Promise<ApiResponse<HealthResponse>> {
    return this.request<HealthResponse>('/api/health/data');
  }

  async getLlmHealth(): Promise<ApiResponse<HealthResponse>> {
    return this.request<HealthResponse>('/api/health/llm');
  }
}

// Export default instance
export const apiClient = new PortAiApiClient();

// Export individual methods for convenience
export const {
  chat,
  classifyIntent,
  getStockPrice,
  getNews,
  getCompanyNews,
  getStockRecommendation,
  getPortfolioRecommendation,
  getShortlist,
  getUserPortfolio,
  executeTrade,
  placeOrder,
  getHealth,
  getDataHealth,
  getLlmHealth,
} = apiClient;
