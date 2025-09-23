import { useState, useCallback, useRef, useEffect } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Badge } from "@/components/ui/badge";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Send, Bot, User, Loader2, AlertCircle, Info } from "lucide-react";
import { apiClient, ChatResponse, ApiResponse, PriceResponse, NewsItemOut } from "@/lib/api";
import { useRefresh } from "@/contexts/RefreshContext";
import PriceWidget from "./PriceWidget";
import NewsWidget from "./NewsWidget";
import ShortlistWidget from "./ShortlistWidget";

interface Message {
  id: string;
  text: string;
  sender: "user" | "bot";
  timestamp: Date;
  route_hint?: string;
  facts?: string;
  request_id?: string;
  isLoading?: boolean;
  error?: string;
  widgets?: {
    priceWidget?: PriceWidgetData;
    newsWidget?: NewsWidgetData;
    shortlistWidget?: ShortlistWidgetData;
  };
}

interface PriceWidgetData {
  ticker: string;
  price: number;
  change: number;
  changePercent: number;
  volume?: number;
  loading?: boolean;
  error?: string;
}

interface NewsWidgetData {
  ticker?: string;
  articles: NewsItemOut[];
  loading?: boolean;
  error?: string;
}

interface ShortlistWidgetData {
  recommendations: Array<{
    ticker: string;
    score: number;
    recommendation: string;
  }>;
  loading?: boolean;
  error?: string;
}

interface ChatViewProps {
  userId?: string;
  className?: string;
}

const ChatView = ({ userId, className }: ChatViewProps) => {
  const [messages, setMessages] = useState<Message[]>([
    {
      id: "1",
      text: "Hello! I'm your AI financial advisor. How can I help you today?",
      sender: "bot",
      timestamp: new Date()
    }
  ]);
  const [inputValue, setInputValue] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const scrollAreaRef = useRef<HTMLDivElement>(null);
  const fetchCacheRef = useRef<Map<string, { timestamp: number; data: any }>>(new Map());
  const debounceTimeoutsRef = useRef<Map<string, NodeJS.Timeout>>(new Map());
  const { triggerRefresh } = useRefresh();

  // Auto-scroll to bottom when new messages are added
  useEffect(() => {
    if (scrollAreaRef.current) {
      scrollAreaRef.current.scrollTop = scrollAreaRef.current.scrollHeight;
    }
  }, [messages]);

  // Debounce function for repeat fetches
  const debounceFetch = useCallback((
    key: string,
    fetchFn: () => Promise<any>,
    delay: number = 30000
  ) => {
    // Clear existing timeout
    const existingTimeout = debounceTimeoutsRef.current.get(key);
    if (existingTimeout) {
      clearTimeout(existingTimeout);
    }

    // Check cache first
    const cached = fetchCacheRef.current.get(key);
    if (cached && Date.now() - cached.timestamp < delay) {
      return Promise.resolve(cached.data);
    }

    // Set new timeout
    const timeout = setTimeout(async () => {
      try {
        const result = await fetchFn();
        fetchCacheRef.current.set(key, {
          timestamp: Date.now(),
          data: result
        });
        debounceTimeoutsRef.current.delete(key);
        return result;
      } catch (error) {
        debounceTimeoutsRef.current.delete(key);
        throw error;
      }
    }, 1000); // 1 second debounce for immediate feedback

    debounceTimeoutsRef.current.set(key, timeout);
    return new Promise((resolve, reject) => {
      const checkResult = () => {
        const cached = fetchCacheRef.current.get(key);
        if (cached) {
          resolve(cached.data);
        } else {
          setTimeout(checkResult, 100);
        }
      };
      checkResult();
    });
  }, []);

  const updateMessage = useCallback((messageId: string, updates: Partial<Message>) => {
    setMessages(prev => prev.map(msg => 
      msg.id === messageId ? { ...msg, ...updates } : msg
    ));
  }, []);

  // Helper function to determine if a refresh should be triggered
  const shouldTriggerRefresh = (answer: string, routeHint?: string): boolean => {
    const answerLower = answer.toLowerCase();
    const refreshKeywords = [
      'trade executed', 'order placed', 'position closed', 'bought', 'sold',
      'portfolio updated', 'trade completed', 'transaction successful',
      'position opened', 'order filled'
    ];
    
    // Check if answer contains trade-related keywords
    const hasTradeKeywords = refreshKeywords.some(keyword => answerLower.includes(keyword));
    
    // Check if route hint indicates a trade action
    const hasTradeRoute = routeHint?.includes('/trade') || routeHint?.includes('/order');
    
    return hasTradeKeywords || hasTradeRoute || false;
  };

  const handleSendMessage = async () => {
    if (!inputValue.trim() || isLoading) return;

    const userMessage: Message = {
      id: Date.now().toString(),
      text: inputValue,
      sender: "user",
      timestamp: new Date()
    };

    setMessages(prev => [...prev, userMessage]);
    const currentInput = inputValue;
    setInputValue("");
    setIsLoading(true);

    // Create bot message placeholder
    const botMessageId = (Date.now() + 1).toString();
    const botMessage: Message = {
      id: botMessageId,
      text: "",
      sender: "bot",
      timestamp: new Date(),
      isLoading: true
    };
    setMessages(prev => [...prev, botMessage]);

    try {
      const response: ApiResponse<ChatResponse> = await apiClient.chat({
        message: currentInput,
        user_context: userId ? { user_id: userId } : undefined
      });

      if (response.success && response.data) {
        // Update bot message with response
        updateMessage(botMessageId, {
          text: response.data.answer,
          route_hint: response.data.route_hint,
          facts: response.data.facts,
          request_id: response.data.request_id,
          isLoading: false
        });

        // Handle route_hint dispatch
        if (response.data.route_hint) {
          await handleRouteHint(botMessageId, response.data.route_hint, response.data.facts);
        }

        // Trigger refresh if the response indicates a portfolio change
        if (shouldTriggerRefresh(response.data.answer, response.data.route_hint)) {
          triggerRefresh();
        }
      } else {
        // Handle error
        updateMessage(botMessageId, {
          text: response.error?.error || "Sorry, I encountered an error. Please try again.",
          isLoading: false,
          error: response.error?.error_type || "unknown_error"
        });
      }
    } catch (error) {
      console.error('Chat API error:', error);
      updateMessage(botMessageId, {
        text: "Sorry, I'm having trouble connecting. Please check your connection and try again.",
        isLoading: false,
        error: "network_error"
      });
    } finally {
      setIsLoading(false);
    }
  };

  const handleRouteHint = async (messageId: string, routeHint: string, facts?: string) => {
    console.log(`Handling route hint: ${routeHint} for message ${messageId}`);
    
    try {
      if (routeHint.startsWith("/fetch/price/")) {
        const ticker = routeHint.split("/").pop();
        if (ticker) {
          await fetchPriceData(messageId, ticker);
        }
      } else if (routeHint === "/fetch/news" || routeHint.startsWith("/fetch/news/")) {
        const ticker = routeHint.split("/").pop();
        if (ticker && ticker !== "news") {
          await fetchNewsData(messageId, ticker);
        } else {
          await fetchNewsData(messageId);
        }
      } else if (routeHint === "/recommend/shortlist") {
        await fetchShortlistData(messageId);
      }
    } catch (error) {
      console.error('Route hint handling error:', error);
      updateMessage(messageId, {
        error: `Failed to load additional data: ${error}`
      });
    }
  };

  const fetchPriceData = async (messageId: string, ticker: string) => {
    updateMessage(messageId, {
      widgets: {
        ...messages.find(m => m.id === messageId)?.widgets,
        priceWidget: { ticker, loading: true }
      }
    });

    try {
      const cacheKey = `price_${ticker}`;
      const response = await debounceFetch(cacheKey, () => apiClient.fetchPrice(ticker));
      
      if (response.success && response.data) {
        const priceData = response.data;
        updateMessage(messageId, {
          widgets: {
            ...messages.find(m => m.id === messageId)?.widgets,
            priceWidget: {
              ticker,
              price: priceData.current_price,
              change: priceData.change,
              changePercent: priceData.change_percent,
              volume: priceData.volume,
              loading: false
            }
          }
        });
      } else {
        updateMessage(messageId, {
          widgets: {
            ...messages.find(m => m.id === messageId)?.widgets,
            priceWidget: {
              ticker,
              loading: false,
              error: response.error?.error || "Failed to fetch price data"
            }
          }
        });
      }
    } catch (error) {
      updateMessage(messageId, {
        widgets: {
          ...messages.find(m => m.id === messageId)?.widgets,
          priceWidget: {
            ticker,
            loading: false,
            error: `Failed to fetch price data: ${error}`
          }
        }
      });
    }
  };

  const fetchNewsData = async (messageId: string, ticker?: string) => {
    updateMessage(messageId, {
      widgets: {
        ...messages.find(m => m.id === messageId)?.widgets,
        newsWidget: { ticker, articles: [], loading: true }
      }
    });

    try {
      const cacheKey = ticker ? `news_${ticker}` : 'news_general';
      const response = await debounceFetch(cacheKey, () => 
        ticker ? apiClient.getCompanyNews(ticker) : apiClient.getNews()
      );
      
      if (response.success && response.data) {
        updateMessage(messageId, {
          widgets: {
            ...messages.find(m => m.id === messageId)?.widgets,
            newsWidget: {
              ticker,
              articles: response.data,
              loading: false
            }
          }
        });
      } else {
        updateMessage(messageId, {
          widgets: {
            ...messages.find(m => m.id === messageId)?.widgets,
            newsWidget: {
              ticker,
              articles: [],
              loading: false,
              error: response.error?.error || "Failed to fetch news data"
            }
          }
        });
      }
    } catch (error) {
      updateMessage(messageId, {
        widgets: {
          ...messages.find(m => m.id === messageId)?.widgets,
          newsWidget: {
            ticker,
            articles: [],
            loading: false,
            error: `Failed to fetch news data: ${error}`
          }
        }
      });
    }
  };

  const fetchShortlistData = async (messageId: string) => {
    updateMessage(messageId, {
      widgets: {
        ...messages.find(m => m.id === messageId)?.widgets,
        shortlistWidget: { recommendations: [], loading: true }
      }
    });

    try {
      const cacheKey = 'shortlist';
      const response = await debounceFetch(cacheKey, () => apiClient.getShortlist());
      
      if (response.success && response.data) {
        const shortlistData = response.data;
        updateMessage(messageId, {
          widgets: {
            ...messages.find(m => m.id === messageId)?.widgets,
            shortlistWidget: {
              recommendations: shortlistData.shortlist || [],
              loading: false
            }
          }
        });
      } else {
        updateMessage(messageId, {
          widgets: {
            ...messages.find(m => m.id === messageId)?.widgets,
            shortlistWidget: {
              recommendations: [],
              loading: false,
              error: response.error?.error || "Failed to fetch shortlist data"
            }
          }
        });
      }
    } catch (error) {
      updateMessage(messageId, {
        widgets: {
          ...messages.find(m => m.id === messageId)?.widgets,
          shortlistWidget: {
            recommendations: [],
            loading: false,
            error: `Failed to fetch shortlist data: ${error}`
          }
        }
      });
    }
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSendMessage();
    }
  };


  return (
    <Card className={`h-full flex flex-col ${className}`}>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <Bot className="h-5 w-5 text-primary" />
          Financial Assistant
        </CardTitle>
      </CardHeader>
      <CardContent className="flex-1 flex flex-col">
        <ScrollArea ref={scrollAreaRef} className="flex-1 pr-4 mb-4">
        <div className="space-y-4" data-testid="chat-messages">
          {messages.map((message) => (
            <div
              key={message.id}
              className={`flex gap-3 ${
                message.sender === "user" ? "justify-end" : "justify-start"
              }`}
              data-testid={`message-${message.id}`}
            >
                {message.sender === "bot" && (
                  <div className="w-8 h-8 rounded-full bg-primary flex items-center justify-center flex-shrink-0">
                    <Bot className="h-4 w-4 text-primary-foreground" />
                  </div>
                )}
                <div
                  className={`max-w-[80%] p-3 rounded-lg ${
                    message.sender === "user"
                      ? "bg-primary text-primary-foreground"
                      : "bg-muted text-muted-foreground"
                  }`}
                >
                  {message.isLoading ? (
                    <div className="flex items-center gap-2">
                      <Loader2 className="h-4 w-4 animate-spin" />
                      <span className="text-sm">Thinking...</span>
                    </div>
                  ) : (
                    <>
                      <p className="text-sm">{message.text}</p>
                      
                      {/* Facts panel */}
                      {message.facts && (
                        <div className="mt-2 p-2 bg-background/50 rounded border-l-2 border-primary">
                          <div className="flex items-start gap-2">
                            <Info className="h-3 w-3 mt-0.5 text-primary flex-shrink-0" />
                            <p className="text-xs text-muted-foreground">{message.facts}</p>
                          </div>
                        </div>
                      )}

                      {/* Error display */}
                      {message.error && (
                        <Alert className="mt-2">
                          <AlertCircle className="h-4 w-4" />
                          <AlertDescription className="text-xs">
                            {message.error}
                          </AlertDescription>
                        </Alert>
                      )}

                      {/* Dynamic widgets */}
                      {message.widgets && (
                        <div className="mt-3">
                          {message.widgets.priceWidget && (
                            <PriceWidget
                              ticker={message.widgets.priceWidget.ticker}
                              price={message.widgets.priceWidget.price}
                              change={message.widgets.priceWidget.change}
                              changePercent={message.widgets.priceWidget.changePercent}
                              volume={message.widgets.priceWidget.volume}
                              loading={message.widgets.priceWidget.loading}
                              error={message.widgets.priceWidget.error}
                            />
                          )}
                          {message.widgets.newsWidget && (
                            <NewsWidget
                              ticker={message.widgets.newsWidget.ticker}
                              articles={message.widgets.newsWidget.articles}
                              loading={message.widgets.newsWidget.loading}
                              error={message.widgets.newsWidget.error}
                              maxArticles={3}
                            />
                          )}
                          {message.widgets.shortlistWidget && (
                            <ShortlistWidget
                              recommendations={message.widgets.shortlistWidget.recommendations}
                              loading={message.widgets.shortlistWidget.loading}
                              error={message.widgets.shortlistWidget.error}
                              maxRecommendations={3}
                            />
                          )}
                        </div>
                      )}

                      {/* Request ID for debugging */}
                      {message.request_id && (
                        <p className="text-xs text-muted-foreground/50 mt-1">
                          Request ID: {message.request_id}
                        </p>
                      )}
                    </>
                  )}
                </div>
                {message.sender === "user" && (
                  <div className="w-8 h-8 rounded-full bg-muted flex items-center justify-center flex-shrink-0">
                    <User className="h-4 w-4 text-muted-foreground" />
                  </div>
                )}
              </div>
            ))}
          </div>
        </ScrollArea>
        
        <div className="flex gap-2">
          <Input
            value={inputValue}
            onChange={(e) => setInputValue(e.target.value)}
            onKeyPress={handleKeyPress}
            placeholder="Ask me about your portfolio..."
            className="flex-1"
            disabled={isLoading}
            data-testid="chat-input"
          />
          <Button 
            onClick={handleSendMessage} 
            size="icon" 
            disabled={isLoading}
            data-testid="send-button"
          >
            {isLoading ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Send className="h-4 w-4" />
            )}
          </Button>
        </div>
      </CardContent>
    </Card>
  );
};

export default ChatView;
