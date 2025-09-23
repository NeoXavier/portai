import { useState, useEffect } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Loader2, TrendingUp, TrendingDown, Eye, Plus, AlertCircle, RefreshCw } from "lucide-react";
import { apiClient, UserPortfolio, PriceResponse, NewsResponse } from "@/lib/api";
import PriceWidget from "@/components/PriceWidget";
import NewsWidget from "@/components/NewsWidget";
import RecommendationsSurface from "@/components/RecommendationsSurface";
import OrdersAndTrades from "@/components/OrdersAndTrades";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from "@/components/ui/dialog";

interface PortfolioDashboardProps {
  userId?: string;
}

interface TickerDetailsModalProps {
  ticker: string;
  isOpen: boolean;
  onClose: () => void;
}

const TickerDetailsModal = ({ ticker, isOpen, onClose }: TickerDetailsModalProps) => {
  const [priceData, setPriceData] = useState<PriceResponse | null>(null);
  const [newsData, setNewsData] = useState<NewsResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (isOpen && ticker) {
      loadTickerData();
    }
  }, [isOpen, ticker]);

  const loadTickerData = async () => {
    setLoading(true);
    setError(null);

    try {
      const [priceResponse, newsResponse] = await Promise.all([
        apiClient.getStockPrice(ticker),
        apiClient.getCompanyNews(ticker, 5)
      ]);

      if (priceResponse.success) {
        setPriceData(priceResponse.data!);
      }

      if (newsResponse.success) {
        setNewsData(newsResponse.data!);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load ticker data');
    } finally {
      setLoading(false);
    }
  };

  return (
    <Dialog open={isOpen} onOpenChange={onClose}>
      <DialogContent className="max-w-4xl max-h-[80vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <Eye className="h-5 w-5" />
            {ticker} Details
          </DialogTitle>
        </DialogHeader>
        
        <div className="space-y-6">
          {loading && (
            <div className="flex items-center justify-center py-8">
              <Loader2 className="h-8 w-8 animate-spin" />
              <span className="ml-2">Loading {ticker} data...</span>
            </div>
          )}

          {error && (
            <Alert>
              <AlertCircle className="h-4 w-4" />
              <AlertDescription>{error}</AlertDescription>
            </Alert>
          )}

          {priceData && (
            <PriceWidget
              ticker={ticker}
              price={priceData.current_price}
              change={priceData.change}
              changePercent={priceData.change_percent}
              volume={priceData.volume}
            />
          )}

          {newsData && (
            <NewsWidget
              ticker={ticker}
              articles={newsData.articles}
              maxArticles={5}
            />
          )}
        </div>
      </DialogContent>
    </Dialog>
  );
};

const PortfolioDashboard = ({ userId = "test_user" }: PortfolioDashboardProps) => {
  const [portfolio, setPortfolio] = useState<UserPortfolio | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedTicker, setSelectedTicker] = useState<string | null>(null);
  const [modalOpen, setModalOpen] = useState(false);
  const [lastRefresh, setLastRefresh] = useState<Date>(new Date());

  const loadPortfolio = async () => {
    setLoading(true);
    setError(null);

    try {
      const response = await apiClient.getUserPortfolio(userId);
      if (response.success && response.data) {
        setPortfolio(response.data);
        setLastRefresh(new Date());
      } else {
        setError(response.error?.error || 'Failed to load portfolio');
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load portfolio');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadPortfolio();
  }, [userId]);

  const handleTickerClick = (ticker: string) => {
    setSelectedTicker(ticker);
    setModalOpen(true);
  };

  const totalValue = portfolio ? Object.values(portfolio.holdings).reduce((sum, holding) => 
    sum + (holding.current_price * holding.shares), 0
  ) : 0;

  const totalPnL = portfolio ? Object.values(portfolio.holdings).reduce((sum, holding) => 
    sum + holding.unrealized_pnl, 0
  ) : 0;

  const totalPnLPercent = portfolio && totalValue > 0 ? (totalPnL / totalValue) * 100 : 0;

  if (loading) {
    return (
      <div className="container mx-auto p-6">
        <div className="flex items-center justify-center py-12">
          <Loader2 className="h-8 w-8 animate-spin" />
          <span className="ml-2">Loading portfolio...</span>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="container mx-auto p-6">
        <Alert>
          <AlertCircle className="h-4 w-4" />
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      </div>
    );
  }

  if (!portfolio) {
    return (
      <div className="container mx-auto p-6">
        <Alert>
          <AlertCircle className="h-4 w-4" />
          <AlertDescription>No portfolio data found</AlertDescription>
        </Alert>
      </div>
    );
  }

  return (
    <div className="container mx-auto p-6 space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-3xl font-bold">Portfolio Dashboard</h1>
        <div className="flex items-center gap-2">
          <span className="text-sm text-muted-foreground">
            Last updated: {lastRefresh.toLocaleTimeString()}
          </span>
          <Button onClick={loadPortfolio} variant="outline" size="sm">
            <RefreshCw className="h-4 w-4 mr-2" />
            Refresh
          </Button>
        </div>
      </div>

      {/* Portfolio Summary */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">Total Equity</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">${portfolio.equity.toLocaleString()}</div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">Portfolio Value</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">${totalValue.toLocaleString()}</div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">Unrealized P&L</CardTitle>
          </CardHeader>
          <CardContent>
            <div className={`text-2xl font-bold flex items-center gap-2 ${
              totalPnL >= 0 ? 'text-green-600' : 'text-red-600'
            }`}>
              {totalPnL >= 0 ? (
                <TrendingUp className="h-5 w-5" />
              ) : (
                <TrendingDown className="h-5 w-5" />
              )}
              ${totalPnL.toLocaleString()}
            </div>
            <div className={`text-sm ${
              totalPnL >= 0 ? 'text-green-600' : 'text-red-600'
            }`}>
              {totalPnLPercent.toFixed(2)}%
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">Positions</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{Object.keys(portfolio.holdings).length}</div>
            <div className="text-sm text-muted-foreground">
              of {portfolio.max_positions} max
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Main Content Tabs */}
      <Tabs defaultValue="holdings" className="space-y-6">
        <TabsList>
          <TabsTrigger value="holdings">Holdings</TabsTrigger>
          <TabsTrigger value="recommendations">Recommendations</TabsTrigger>
          <TabsTrigger value="trading">Trading</TabsTrigger>
        </TabsList>

        <TabsContent value="holdings" className="space-y-6">
          {/* Holdings Table */}
          <Card>
            <CardHeader>
              <CardTitle>Holdings</CardTitle>
            </CardHeader>
            <CardContent>
              {Object.keys(portfolio.holdings).length === 0 ? (
                <div className="text-center py-8 text-muted-foreground">
                  No holdings found. Start by adding some positions!
                </div>
              ) : (
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Symbol</TableHead>
                      <TableHead>Shares</TableHead>
                      <TableHead>Entry Price</TableHead>
                      <TableHead>Current Price</TableHead>
                      <TableHead>Market Value</TableHead>
                      <TableHead>Unrealized P&L</TableHead>
                      <TableHead>Actions</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {Object.entries(portfolio.holdings).map(([ticker, holding]) => (
                      <TableRow key={ticker}>
                        <TableCell>
                          <Button
                            variant="link"
                            className="p-0 h-auto font-semibold"
                            onClick={() => handleTickerClick(ticker)}
                          >
                            {ticker}
                          </Button>
                        </TableCell>
                        <TableCell>{holding.shares.toLocaleString()}</TableCell>
                        <TableCell>${holding.entry_price.toFixed(2)}</TableCell>
                        <TableCell>${holding.current_price.toFixed(2)}</TableCell>
                        <TableCell>${(holding.current_price * holding.shares).toLocaleString()}</TableCell>
                        <TableCell>
                          <div className={`flex items-center gap-1 ${
                            holding.unrealized_pnl >= 0 ? 'text-green-600' : 'text-red-600'
                          }`}>
                            {holding.unrealized_pnl >= 0 ? (
                              <TrendingUp className="h-3 w-3" />
                            ) : (
                              <TrendingDown className="h-3 w-3" />
                            )}
                            <span>${holding.unrealized_pnl.toFixed(2)}</span>
                            <span className="text-xs">
                              ({holding.unrealized_pnl_percent.toFixed(2)}%)
                            </span>
                          </div>
                        </TableCell>
                        <TableCell>
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={() => handleTickerClick(ticker)}
                          >
                            <Eye className="h-3 w-3 mr-1" />
                            View
                          </Button>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              )}
            </CardContent>
          </Card>

          {/* Watchlist */}
          {portfolio.watchlist && portfolio.watchlist.length > 0 && (
            <Card>
              <CardHeader>
                <CardTitle>Watchlist</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="flex flex-wrap gap-2">
                  {portfolio.watchlist.map((ticker) => (
                    <Badge
                      key={ticker}
                      variant="secondary"
                      className="cursor-pointer hover:bg-primary hover:text-primary-foreground"
                      onClick={() => handleTickerClick(ticker)}
                    >
                      {ticker}
                    </Badge>
                  ))}
                </div>
              </CardContent>
            </Card>
          )}
        </TabsContent>

        <TabsContent value="recommendations">
          <RecommendationsSurface 
            userId={userId} 
            onPortfolioUpdate={loadPortfolio}
          />
        </TabsContent>

        <TabsContent value="trading">
          <OrdersAndTrades 
            userId={userId} 
            onPortfolioUpdate={loadPortfolio}
          />
        </TabsContent>
      </Tabs>

      {/* Ticker Details Modal */}
      {selectedTicker && (
        <TickerDetailsModal
          ticker={selectedTicker}
          isOpen={modalOpen}
          onClose={() => {
            setModalOpen(false);
            setSelectedTicker(null);
          }}
        />
      )}
    </div>
  );
};

export default PortfolioDashboard;
