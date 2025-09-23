import { useState, useEffect } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Badge } from "@/components/ui/badge";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger, DialogFooter } from "@/components/ui/dialog";
import { Loader2, Plus, AlertCircle, CheckCircle, XCircle, Clock } from "lucide-react";
import { apiClient, OrderResponse, TradeResponse } from "@/lib/api";

interface OrdersAndTradesProps {
  userId: string;
  onPortfolioUpdate?: () => void;
}

interface PendingOrder {
  id: string;
  ticker: string;
  action: string;
  quantity: number;
  price: number;
  order_type: string;
  status: 'pending' | 'confirmed' | 'failed';
  created_at: string;
  error?: string;
}

interface QuickTrade {
  ticker: string;
  action: 'BUY' | 'SELL' | 'CLOSE';
  quantity: number;
  price?: number;
}

const OrdersAndTrades = ({ userId, onPortfolioUpdate }: OrdersAndTradesProps) => {
  const [orders, setOrders] = useState<PendingOrder[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  
  // Quick Trade State
  const [quickTrade, setQuickTrade] = useState<QuickTrade>({
    ticker: '',
    action: 'BUY',
    quantity: 1
  });
  const [quickTradeOpen, setQuickTradeOpen] = useState(false);
  const [quickTradeLoading, setQuickTradeLoading] = useState(false);
  
  // Limit Order State
  const [limitOrder, setLimitOrder] = useState({
    ticker: '',
    action: 'BUY',
    quantity: 1,
    price: 0,
    order_type: 'LIMIT'
  });
  const [limitOrderOpen, setLimitOrderOpen] = useState(false);
  const [limitOrderLoading, setLimitOrderLoading] = useState(false);

  const [actionResults, setActionResults] = useState<Map<string, { status: 'success' | 'error'; message: string }>>(new Map());

  const executeQuickTrade = async () => {
    if (!quickTrade.ticker || quickTrade.quantity <= 0) return;

    setQuickTradeLoading(true);
    const actionId = `trade-${Date.now()}`;

    try {
      const response = await apiClient.executeTrade({
        user_id: userId,
        ticker: quickTrade.ticker,
        action: quickTrade.action,
        quantity: quickTrade.quantity,
        price: quickTrade.price
      });

      if (response.success) {
        setActionResults(prev => new Map([...prev, [actionId, { 
          status: 'success', 
          message: `Successfully executed ${quickTrade.action} for ${quickTrade.ticker}` 
        }]]));
        
        // Reset form
        setQuickTrade({
          ticker: '',
          action: 'BUY',
          quantity: 1
        });
        setQuickTradeOpen(false);
        
        // Refresh portfolio
        if (onPortfolioUpdate) {
          onPortfolioUpdate();
        }
      } else {
        setActionResults(prev => new Map([...prev, [actionId, { 
          status: 'error', 
          message: response.error?.error || 'Trade execution failed' 
        }]]));
      }
    } catch (err) {
      setActionResults(prev => new Map([...prev, [actionId, { 
        status: 'error', 
        message: err instanceof Error ? err.message : 'Unknown error occurred' 
      }]]));
    } finally {
      setQuickTradeLoading(false);
    }
  };

  const placeLimitOrder = async () => {
    if (!limitOrder.ticker || limitOrder.quantity <= 0 || limitOrder.price <= 0) return;

    setLimitOrderLoading(true);
    const actionId = `order-${Date.now()}`;

    try {
      const response = await apiClient.placeOrder({
        user_id: userId,
        ticker: limitOrder.ticker,
        action: limitOrder.action,
        quantity: limitOrder.quantity,
        price: limitOrder.price,
        order_type: limitOrder.order_type
      });

      if (response.success && response.data) {
        // Add to orders list
        const newOrder: PendingOrder = {
          id: response.data.order_id || actionId,
          ticker: limitOrder.ticker,
          action: limitOrder.action,
          quantity: limitOrder.quantity,
          price: limitOrder.price,
          order_type: limitOrder.order_type,
          status: 'pending',
          created_at: new Date().toISOString()
        };
        
        setOrders(prev => [newOrder, ...prev]);
        
        setActionResults(prev => new Map([...prev, [actionId, { 
          status: 'success', 
          message: `Successfully placed ${limitOrder.order_type} order for ${limitOrder.ticker}` 
        }]]));
        
        // Reset form
        setLimitOrder({
          ticker: '',
          action: 'BUY',
          quantity: 1,
          price: 0,
          order_type: 'LIMIT'
        });
        setLimitOrderOpen(false);
      } else {
        setActionResults(prev => new Map([...prev, [actionId, { 
          status: 'error', 
          message: response.error?.error || 'Order placement failed' 
        }]]));
      }
    } catch (err) {
      setActionResults(prev => new Map([...prev, [actionId, { 
        status: 'error', 
        message: err instanceof Error ? err.message : 'Unknown error occurred' 
      }]]));
    } finally {
      setLimitOrderLoading(false);
    }
  };

  const dismissResult = (actionId: string) => {
    setActionResults(prev => {
      const newMap = new Map(prev);
      newMap.delete(actionId);
      return newMap;
    });
  };

  const getStatusBadge = (status: string) => {
    switch (status) {
      case 'pending':
        return <Badge variant="secondary"><Clock className="h-3 w-3 mr-1" />Pending</Badge>;
      case 'confirmed':
        return <Badge variant="default"><CheckCircle className="h-3 w-3 mr-1" />Confirmed</Badge>;
      case 'failed':
        return <Badge variant="destructive"><XCircle className="h-3 w-3 mr-1" />Failed</Badge>;
      default:
        return <Badge variant="outline">{status}</Badge>;
    }
  };

  const getActionBadgeVariant = (action: string) => {
    switch (action) {
      case 'BUY':
        return 'default' as const;
      case 'SELL':
        return 'destructive' as const;
      case 'CLOSE':
        return 'destructive' as const;
      default:
        return 'outline' as const;
    }
  };

  return (
    <div className="space-y-6">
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
              <XCircle className="h-3 w-3" />
            </Button>
          </div>
        </Alert>
      ))}

      {/* Quick Trades */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center justify-between">
            Quick Trades
            <Dialog open={quickTradeOpen} onOpenChange={setQuickTradeOpen}>
              <DialogTrigger asChild>
                <Button>
                  <Plus className="h-4 w-4 mr-2" />
                  New Trade
                </Button>
              </DialogTrigger>
              <DialogContent>
                <DialogHeader>
                  <DialogTitle>Execute Quick Trade</DialogTitle>
                </DialogHeader>
                <div className="space-y-4">
                  <div>
                    <Label htmlFor="ticker">Ticker Symbol</Label>
                    <Input
                      id="ticker"
                      value={quickTrade.ticker}
                      onChange={(e) => setQuickTrade(prev => ({ ...prev, ticker: e.target.value.toUpperCase() }))}
                      placeholder="e.g., AAPL"
                    />
                  </div>
                  <div>
                    <Label htmlFor="action">Action</Label>
                    <Select value={quickTrade.action} onValueChange={(value) => setQuickTrade(prev => ({ ...prev, action: value as 'BUY' | 'SELL' | 'CLOSE' }))}>
                      <SelectTrigger>
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="BUY">Buy</SelectItem>
                        <SelectItem value="SELL">Sell</SelectItem>
                        <SelectItem value="CLOSE">Close Position</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>
                  <div>
                    <Label htmlFor="quantity">Quantity</Label>
                    <Input
                      id="quantity"
                      type="number"
                      min="1"
                      value={quickTrade.quantity}
                      onChange={(e) => setQuickTrade(prev => ({ ...prev, quantity: parseInt(e.target.value) || 1 }))}
                    />
                  </div>
                  <div>
                    <Label htmlFor="price">Price (Optional)</Label>
                    <Input
                      id="price"
                      type="number"
                      step="0.01"
                      value={quickTrade.price || ''}
                      onChange={(e) => setQuickTrade(prev => ({ ...prev, price: parseFloat(e.target.value) || undefined }))}
                      placeholder="Leave empty for market price"
                    />
                  </div>
                </div>
                <DialogFooter>
                  <Button variant="outline" onClick={() => setQuickTradeOpen(false)}>
                    Cancel
                  </Button>
                  <Button 
                    onClick={executeQuickTrade}
                    disabled={quickTradeLoading || !quickTrade.ticker || quickTrade.quantity <= 0}
                  >
                    {quickTradeLoading ? (
                      <>
                        <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                        Executing...
                      </>
                    ) : (
                      'Execute Trade'
                    )}
                  </Button>
                </DialogFooter>
              </DialogContent>
            </Dialog>
          </CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-sm text-muted-foreground">
            Execute immediate trades at market price or specified price.
          </p>
        </CardContent>
      </Card>

      {/* Limit Orders */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center justify-between">
            Limit Orders
            <Dialog open={limitOrderOpen} onOpenChange={setLimitOrderOpen}>
              <DialogTrigger asChild>
                <Button variant="outline">
                  <Plus className="h-4 w-4 mr-2" />
                  New Order
                </Button>
              </DialogTrigger>
              <DialogContent>
                <DialogHeader>
                  <DialogTitle>Place Limit Order</DialogTitle>
                </DialogHeader>
                <div className="space-y-4">
                  <div>
                    <Label htmlFor="order-ticker">Ticker Symbol</Label>
                    <Input
                      id="order-ticker"
                      value={limitOrder.ticker}
                      onChange={(e) => setLimitOrder(prev => ({ ...prev, ticker: e.target.value.toUpperCase() }))}
                      placeholder="e.g., AAPL"
                    />
                  </div>
                  <div>
                    <Label htmlFor="order-action">Action</Label>
                    <Select value={limitOrder.action} onValueChange={(value) => setLimitOrder(prev => ({ ...prev, action: value as 'BUY' | 'SELL' }))}>
                      <SelectTrigger>
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="BUY">Buy</SelectItem>
                        <SelectItem value="SELL">Sell</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>
                  <div>
                    <Label htmlFor="order-quantity">Quantity</Label>
                    <Input
                      id="order-quantity"
                      type="number"
                      min="1"
                      value={limitOrder.quantity}
                      onChange={(e) => setLimitOrder(prev => ({ ...prev, quantity: parseInt(e.target.value) || 1 }))}
                    />
                  </div>
                  <div>
                    <Label htmlFor="order-price">Limit Price</Label>
                    <Input
                      id="order-price"
                      type="number"
                      step="0.01"
                      min="0.01"
                      value={limitOrder.price || ''}
                      onChange={(e) => setLimitOrder(prev => ({ ...prev, price: parseFloat(e.target.value) || 0 }))}
                      placeholder="Enter limit price"
                    />
                  </div>
                </div>
                <DialogFooter>
                  <Button variant="outline" onClick={() => setLimitOrderOpen(false)}>
                    Cancel
                  </Button>
                  <Button 
                    onClick={placeLimitOrder}
                    disabled={limitOrderLoading || !limitOrder.ticker || limitOrder.quantity <= 0 || limitOrder.price <= 0}
                  >
                    {limitOrderLoading ? (
                      <>
                        <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                        Placing...
                      </>
                    ) : (
                      'Place Order'
                    )}
                  </Button>
                </DialogFooter>
              </DialogContent>
            </Dialog>
          </CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-sm text-muted-foreground">
            Place limit orders that will execute when the price reaches your specified level.
          </p>
        </CardContent>
      </Card>

      {/* Pending Orders */}
      <Card>
        <CardHeader>
          <CardTitle>Pending Orders</CardTitle>
        </CardHeader>
        <CardContent>
          {orders.length === 0 ? (
            <div className="text-center py-8 text-muted-foreground">
              No pending orders
            </div>
          ) : (
            <div className="space-y-3">
              {orders.map((order) => (
                <div key={order.id} className="p-4 border rounded-lg">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-3">
                      <div>
                        <div className="flex items-center gap-2">
                          <span className="font-semibold">{order.ticker}</span>
                          <Badge variant={getActionBadgeVariant(order.action)}>
                            {order.action}
                          </Badge>
                          {getStatusBadge(order.status)}
                        </div>
                        <p className="text-sm text-muted-foreground">
                          {order.quantity} shares @ ${order.price.toFixed(2)} ({order.order_type})
                        </p>
                        <p className="text-xs text-muted-foreground">
                          {new Date(order.created_at).toLocaleString()}
                        </p>
                      </div>
                    </div>
                    {order.error && (
                      <Alert variant="destructive" className="w-auto">
                        <AlertCircle className="h-4 w-4" />
                        <AlertDescription className="text-xs">
                          {order.error}
                        </AlertDescription>
                      </Alert>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
};

export default OrdersAndTrades;
