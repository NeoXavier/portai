# Frontend ↔ Backend Integration Guide

This document provides a comprehensive mapping between frontend components and backend endpoints, along with data flow diagrams and integration patterns.

## Table of Contents
1. [Component-Endpoint Mapping](#component-endpoint-mapping)
2. [Data Flow Diagrams](#data-flow-diagrams)
3. [Route Hint Mapping](#route-hint-mapping)
4. [Integration Patterns](#integration-patterns)
5. [State Management](#state-management)

## Component-Endpoint Mapping

### Frontend Components → Backend Endpoints

| Component | Primary Endpoint | Props Expected | State Slice | Description |
|-----------|------------------|----------------|-------------|-------------|
| **Chatbot** | `POST /api/chat` | `message: string`, `user_context?: object` | `messages: Message[]`, `inputValue: string` | Chat interface with AI responses |
| **News** | `GET /api/fetch/news` | `query?: string`, `limit?: number` | `newsItems: NewsItem[]` | General financial news |
| **News** | `GET /api/fetch/news/{ticker}` | `ticker: string`, `limit?: number` | `newsItems: NewsItem[]` | Company-specific news |
| **Portfolio** | `GET /api/users/{user_id}/portfolio` | `userId: string` | `holdings: Holding[]`, `equity: number` | User portfolio holdings |
| **Watchlist** | `GET /api/users/{user_id}/portfolio` (watchlist field) | `userId: string` | `watchlistItems: WatchlistItem[]` | User watchlist items |
| **FinancialSummary** | `GET /api/users/{user_id}/portfolio` | `userId: string` | `summaryData: SummaryData[]` | Portfolio summary stats |

### Recommendation Components

| Component | Endpoint | Props | State | Description |
|-----------|----------|-------|-------|-------------|
| **StockRecommendation** | `POST /api/recommend/stock/{ticker}` | `ticker: string`, `userContext?: object` | `recommendation: StockRecommendation` | Single stock recommendation |
| **PortfolioRecommendation** | `POST /api/recommend/portfolio` | `userContext: {user_id: string}` | `recommendations: Recommendation[]` | Portfolio-wide recommendations |
| **ShortlistView** | `GET /api/recommend/shortlist` | None | `shortlist: ShortlistResponse` | Top stock picks |

### Trading Components

| Component | Endpoint | Props | State | Description |
|-----------|----------|-------|-------|-------------|
| **TradeDialog** | `POST /api/users/{user_id}/trade` | `userId: string`, `tradeData: TradeRequest` | `tradeResult: TradeResponse` | Execute trades |
| **OrderDialog** | `POST /api/users/{user_id}/orders` | `userId: string`, `orderData: OrderRequest` | `orderResult: OrderResponse` | Place orders |
| **PriceWidget** | `GET /api/fetch/price/{ticker}` | `ticker: string` | `priceData: PriceResponse` | Real-time stock prices |

## Data Flow Diagrams

### 1. Chat Flow
```
User Input → Chatbot Component → /api/chat → ChatResponse
                ↓
    Route Hint → Component Router → Specific Component
                ↓
    Facts → Display Context → User
```

### 2. Portfolio Data Flow
```
Dashboard → Portfolio Component → /api/users/{user_id}/portfolio → UserPortfolio
                ↓
    Holdings → Display Holdings → User
    Watchlist → Watchlist Component → Display Watchlist → User
    Summary → FinancialSummary → Display Stats → User
```

### 3. News Data Flow
```
News Component → /api/fetch/news → NewsResponse
        ↓
    NewsItems → Display News → User
    
OR

News Component → /api/fetch/news/{ticker} → NewsResponse
        ↓
    Company News → Display News → User
```

### 4. Recommendation Flow
```
User Request → Recommendation Component → /api/recommend/* → Recommendation
        ↓
    Recommendation → Display Analysis → User
        ↓
    User Action → Trade/Order Component → /api/users/{user_id}/trade|orders
```

## Route Hint Mapping

The chat endpoint returns a `route_hint` field that suggests which component should handle the response. Here's the mapping:

| Route Hint | Component | Action |
|------------|-----------|--------|
| `/api/chat` | Chatbot | Display chat response |
| `/api/fetch/price/{ticker}` | PriceWidget | Show stock price |
| `/api/fetch/news` | News | Display general news |
| `/api/fetch/news/{ticker}` | News | Display company news |
| `/api/recommend/shortlist` | ShortlistView | Show shortlist |
| `/api/recommend/stock/{ticker}` | StockRecommendation | Show stock recommendation |
| `/api/recommend/portfolio` | PortfolioRecommendation | Show portfolio recommendations |
| `/api/users/{user_id}/portfolio` | Portfolio | Show user portfolio |
| `/api/users/{user_id}/trade` | TradeDialog | Execute trade |
| `/api/users/{user_id}/orders` | OrderDialog | Place order |

### Route Hint Handler Implementation

```typescript
// In Chatbot component
const handleRouteHint = (routeHint: string, response: ChatResponse) => {
  switch (true) {
    case routeHint.includes('/fetch/price/'):
      // Extract ticker and show in PriceWidget
      const ticker = routeHint.split('/').pop();
      showPriceWidget(ticker, response.facts);
      break;
      
    case routeHint.includes('/fetch/news/'):
      // Show news in News component
      showNews(response.facts);
      break;
      
    case routeHint.includes('/recommend/shortlist'):
      // Show shortlist
      showShortlist(response.facts);
      break;
      
    case routeHint.includes('/recommend/stock/'):
      // Show stock recommendation
      showStockRecommendation(response.facts);
      break;
      
    case routeHint.includes('/users/') && routeHint.includes('/portfolio'):
      // Refresh portfolio data
      refreshPortfolio(response.intent.user_id);
      break;
      
    default:
      // Default chat display
      displayChatMessage(response);
  }
};
```

## Integration Patterns

### 1. Chat-Driven Navigation

The chat interface can trigger updates to other components based on the `route_hint`:

```typescript
// Chatbot component integration
const sendMessage = async (message: string) => {
  const response = await apiClient.chat({
    message,
    user_context: { user_id: currentUserId }
  });
  
  if (response.success && response.data) {
    // Add to chat history
    addMessage(response.data.answer);
    
    // Handle route hint
    handleRouteHint(response.data.route_hint, response.data);
  }
};
```

### 2. Real-time Data Updates

Components can be updated in real-time based on chat responses:

```typescript
// Portfolio component with chat integration
const Portfolio = ({ userId }) => {
  const [portfolio, setPortfolio] = useState(null);
  
  // Listen for portfolio updates from chat
  useEffect(() => {
    const handlePortfolioUpdate = (data) => {
      if (data.route_hint?.includes('/portfolio')) {
        refreshPortfolio();
      }
    };
    
    chatEventBus.on('portfolioUpdate', handlePortfolioUpdate);
    return () => chatEventBus.off('portfolioUpdate', handlePortfolioUpdate);
  }, []);
  
  const refreshPortfolio = async () => {
    const response = await apiClient.getUserPortfolio(userId);
    if (response.success) {
      setPortfolio(response.data);
    }
  };
};
```

### 3. Error Handling Pattern

```typescript
// Consistent error handling across components
const handleApiCall = async (apiCall: () => Promise<ApiResponse<any>>) => {
  try {
    const response = await apiCall();
    
    if (!response.success) {
      throw new Error(response.error?.error || 'API call failed');
    }
    
    return response.data;
  } catch (error) {
    console.error('API Error:', error);
    toast.error(error.message);
    return null;
  }
};
```

## State Management

### Component State Structure

```typescript
// Dashboard state
interface DashboardState {
  user: {
    id: string;
    name: string;
    equity: number;
  };
  portfolio: {
    holdings: Holding[];
    watchlist: string[];
    summary: PortfolioSummary;
  };
  chat: {
    messages: Message[];
    isTyping: boolean;
  };
  news: {
    items: NewsItem[];
    loading: boolean;
  };
  recommendations: {
    stock: StockRecommendation | null;
    portfolio: PortfolioRecommendation | null;
    shortlist: ShortlistResponse | null;
  };
}
```

### Data Synchronization

Components should synchronize data through shared state or event bus:

```typescript
// Event bus for component communication
class ChatEventBus {
  private listeners: Map<string, Function[]> = new Map();
  
  on(event: string, callback: Function) {
    if (!this.listeners.has(event)) {
      this.listeners.set(event, []);
    }
    this.listeners.get(event)!.push(callback);
  }
  
  emit(event: string, data: any) {
    const callbacks = this.listeners.get(event) || [];
    callbacks.forEach(callback => callback(data));
  }
}

export const chatEventBus = new ChatEventBus();
```

## Implementation Checklist

- [ ] Create typed API client (`frontend/src/lib/api.ts`)
- [ ] Update Chatbot component to use real API
- [ ] Implement route hint handling in Chatbot
- [ ] Update Portfolio component to fetch real data
- [ ] Update News component to fetch real news
- [ ] Create Watchlist component with real data
- [ ] Implement FinancialSummary with real portfolio data
- [ ] Add error handling and loading states
- [ ] Implement data synchronization between components
- [ ] Add user authentication context
- [ ] Test all endpoint integrations

## Environment Configuration

```env
# Frontend environment variables
VITE_API_BASE_URL=http://localhost:8000
VITE_WS_URL=ws://localhost:8000/ws
VITE_APP_NAME=PortAI
VITE_APP_VERSION=1.0.0
```

## Next Steps

1. **Phase 1**: Implement basic API integration for all components
2. **Phase 2**: Add real-time updates and data synchronization
3. **Phase 3**: Implement advanced features (trading, orders)
4. **Phase 4**: Add user authentication and personalization
5. **Phase 5**: Optimize performance and add caching
