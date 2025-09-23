import { useState, useEffect } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Loader2, TrendingUp, TrendingDown, CheckCircle, XCircle, AlertCircle, ArrowUp, ArrowDown, X, Plus } from "lucide-react";
import { apiClient, PortfolioRecommendation } from "@/lib/api";

interface RecommendationsSurfaceProps {
  userId: string;
  onPortfolioUpdate?: () => void;
}

interface RecommendationAction {
  id: string;
  action: 'buy' | 'sell' | 'add' | 'close';
  ticker: string;
  quantity?: number;
  price?: number;
  reasoning: string;
  status: 'pending' | 'applying' | 'success' | 'error';
  error?: string;
}

const RecommendationsSurface = ({ userId, onPortfolioUpdate }: RecommendationsSurfaceProps) => {
  const [recommendations, setRecommendations] = useState<PortfolioRecommendation | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [applyingActions, setApplyingActions] = useState<Set<string>>(new Set());
  const [actionResults, setActionResults] = useState<Map<string, { status: 'success' | 'error'; message: string }>>(new Map());

  useEffect(() => {
    loadRecommendations();
  }, [userId]);

  const loadRecommendations = async () => {
    setLoading(true);
    setError(null);

    try {
      const response = await apiClient.getPortfolioRecommendation({ user_id: userId });
      if (response.success && response.data) {
        setRecommendations(response.data);
      } else {
        setError(response.error?.error || 'Failed to load recommendations');
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load recommendations');
    } finally {
      setLoading(false);
    }
  };

  const applyRecommendation = async (action: RecommendationAction) => {
    setApplyingActions(prev => new Set([...prev, action.id]));

    try {
      if (action.action === 'buy' || action.action === 'sell' || action.action === 'close') {
        // Use trade endpoint
        const tradeResponse = await apiClient.executeTrade({
          user_id: userId,
          ticker: action.ticker,
          action: action.action.toUpperCase(),
          quantity: action.quantity || 1,
          price: action.price
        });

        if (tradeResponse.success) {
          setActionResults(prev => new Map([...prev, [action.id, { 
            status: 'success', 
            message: `Successfully executed ${action.action} for ${action.ticker}` 
          }]]));
          
          // Refresh portfolio if callback provided
          if (onPortfolioUpdate) {
            onPortfolioUpdate();
          }
        } else {
          setActionResults(prev => new Map([...prev, [action.id, { 
            status: 'error', 
            message: tradeResponse.error?.error || 'Trade execution failed' 
          }]]));
        }
      } else if (action.action === 'add') {
        // Use order endpoint for limit orders
        const orderResponse = await apiClient.placeOrder({
          user_id: userId,
          ticker: action.ticker,
          action: 'BUY',
          quantity: action.quantity || 1,
          price: action.price || 0,
          order_type: 'LIMIT'
        });

        if (orderResponse.success) {
          setActionResults(prev => new Map([...prev, [action.id, { 
            status: 'success', 
            message: `Successfully placed limit order for ${action.ticker}` 
          }]]));
        } else {
          setActionResults(prev => new Map([...prev, [action.id, { 
            status: 'error', 
            message: orderResponse.error?.error || 'Order placement failed' 
          }]]));
        }
      }
    } catch (err) {
      setActionResults(prev => new Map([...prev, [action.id, { 
        status: 'error', 
        message: err instanceof Error ? err.message : 'Unknown error occurred' 
      }]]));
    } finally {
      setApplyingActions(prev => {
        const newSet = new Set(prev);
        newSet.delete(action.id);
        return newSet;
      });
    }
  };

  const dismissResult = (actionId: string) => {
    setActionResults(prev => {
      const newMap = new Map(prev);
      newMap.delete(actionId);
      return newMap;
    });
  };

  const getActionIcon = (action: string) => {
    switch (action) {
      case 'buy':
        return <ArrowUp className="h-4 w-4 text-green-600" />;
      case 'sell':
        return <ArrowDown className="h-4 w-4 text-red-600" />;
      case 'close':
        return <X className="h-4 w-4 text-red-600" />;
      case 'add':
        return <Plus className="h-4 w-4 text-blue-600" />;
      default:
        return <CheckCircle className="h-4 w-4" />;
    }
  };

  const getActionBadgeVariant = (action: string) => {
    switch (action) {
      case 'buy':
        return 'default' as const;
      case 'sell':
        return 'destructive' as const;
      case 'close':
        return 'destructive' as const;
      case 'add':
        return 'secondary' as const;
      default:
        return 'outline' as const;
    }
  };

  if (loading) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>Portfolio Recommendations</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="flex items-center justify-center py-8">
            <Loader2 className="h-8 w-8 animate-spin" />
            <span className="ml-2">Loading recommendations...</span>
          </div>
        </CardContent>
      </Card>
    );
  }

  if (error) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>Portfolio Recommendations</CardTitle>
        </CardHeader>
        <CardContent>
          <Alert>
            <AlertCircle className="h-4 w-4" />
            <AlertDescription>{error}</AlertDescription>
          </Alert>
        </CardContent>
      </Card>
    );
  }

  if (!recommendations || (!recommendations.buy_recommendations && !recommendations.sell_recommendations)) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>Portfolio Recommendations</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="text-center py-8 text-muted-foreground">
            No recommendations available at this time.
          </div>
        </CardContent>
      </Card>
    );
  }

  // Flatten all recommendations into a single array
  const allRecommendations: RecommendationAction[] = [
    ...(recommendations.buy_recommendations || []).map((rec, index) => ({
      id: `buy-${index}`,
      action: 'buy' as const,
      ticker: rec.ticker,
      quantity: rec.quantity,
      price: rec.price,
      reasoning: rec.reasoning,
      status: 'pending' as const
    })),
    ...(recommendations.sell_recommendations || []).map((rec, index) => ({
      id: `sell-${index}`,
      action: 'sell' as const,
      ticker: rec.ticker,
      quantity: rec.quantity,
      price: rec.price,
      reasoning: rec.reasoning,
      status: 'pending' as const
    })),
    ...(recommendations.add_recommendations || []).map((rec, index) => ({
      id: `add-${index}`,
      action: 'add' as const,
      ticker: rec.ticker,
      quantity: rec.quantity,
      price: rec.price,
      reasoning: rec.reasoning,
      status: 'pending' as const
    }))
  ];

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center justify-between">
          Portfolio Recommendations
          <Button onClick={loadRecommendations} variant="outline" size="sm">
            Refresh
          </Button>
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        {/* Action Results */}
        {Array.from(actionResults.entries()).map(([actionId, result]) => (
          <Alert key={actionId} variant={result.status === 'success' ? 'default' : 'destructive'}>
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                {result.status === 'success' ? (
                  <CheckCircle className="h-4 w-4" />
                ) : (
                  <XCircle className="h-4 w-4" />
                )}
                <AlertDescription>{result.message}</AlertDescription>
              </div>
              <Button
                variant="ghost"
                size="sm"
                onClick={() => dismissResult(actionId)}
              >
                <X className="h-3 w-3" />
              </Button>
            </div>
          </Alert>
        ))}

        {/* Recommendations List */}
        <div className="space-y-3">
          {allRecommendations.map((recommendation) => {
            const isApplying = applyingActions.has(recommendation.id);
            const result = actionResults.get(recommendation.id);

            return (
              <div
                key={recommendation.id}
                className="p-4 border rounded-lg space-y-3"
              >
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    {getActionIcon(recommendation.action)}
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="font-semibold">{recommendation.ticker}</span>
                        <Badge variant={getActionBadgeVariant(recommendation.action)}>
                          {recommendation.action.toUpperCase()}
                        </Badge>
                      </div>
                      <p className="text-sm text-muted-foreground">
                        {recommendation.quantity && `Qty: ${recommendation.quantity}`}
                        {recommendation.price && ` | Price: $${recommendation.price.toFixed(2)}`}
                      </p>
                    </div>
                  </div>
                  <Button
                    onClick={() => applyRecommendation(recommendation)}
                    disabled={isApplying || !!result}
                    variant={recommendation.action === 'sell' || recommendation.action === 'close' ? 'destructive' : 'default'}
                    size="sm"
                  >
                    {isApplying ? (
                      <>
                        <Loader2 className="h-3 w-3 mr-2 animate-spin" />
                        Applying...
                      </>
                    ) : result ? (
                      result.status === 'success' ? (
                        <>
                          <CheckCircle className="h-3 w-3 mr-2" />
                          Applied
                        </>
                      ) : (
                        <>
                          <XCircle className="h-3 w-3 mr-2" />
                          Failed
                        </>
                      )
                    ) : (
                      'Apply'
                    )}
                  </Button>
                </div>
                
                <p className="text-sm text-muted-foreground">
                  {recommendation.reasoning}
                </p>
              </div>
            );
          })}
        </div>
      </CardContent>
    </Card>
  );
};

export default RecommendationsSurface;
