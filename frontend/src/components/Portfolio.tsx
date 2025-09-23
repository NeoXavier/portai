import { useState, useEffect } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { TrendingUp, TrendingDown, Loader2 } from "lucide-react";
import { apiClient, PortfolioSummary } from "@/lib/api";
import { useRefresh } from "@/contexts/RefreshContext";

interface PortfolioProps {
  userId: string;
}

const Portfolio = ({ userId }: PortfolioProps) => {
  const [portfolio, setPortfolio] = useState<PortfolioSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const { refreshKey } = useRefresh();

  useEffect(() => {
    const fetchPortfolio = async () => {
      try {
        setLoading(true);
        const response = await apiClient.getUserPortfolio(userId);
        
        if (response.success && response.data) {
          setPortfolio(response.data);
          setError(null);
        } else {
          setError(response.error?.error || 'Failed to fetch portfolio data');
        }
      } catch (err) {
        setError('Network error while fetching portfolio data');
      } finally {
        setLoading(false);
      }
    };

    fetchPortfolio();
  }, [userId, refreshKey]);

  if (loading) {
    return (
      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Portfolio Holdings</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="flex items-center justify-center h-32">
            <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
          </div>
        </CardContent>
      </Card>
    );
  }

  if (error) {
    return (
      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Portfolio Holdings</CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-destructive text-center text-sm">
            Error loading portfolio: {error}
          </p>
        </CardContent>
      </Card>
    );
  }

  const holdings = portfolio?.holdings || [];

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-lg">Portfolio Holdings</CardTitle>
      </CardHeader>
      <CardContent>
        {holdings.length === 0 ? (
          <p className="text-muted-foreground text-center text-sm">
            No holdings found
          </p>
        ) : (
          <div className="space-y-3">
            {holdings.map((holding, index) => {
              const pnlPercent = holding.unrealized_pnl_percent || 0;
              const currentPrice = holding.current_value || holding.highest_close || 0;
              
              return (
                <div key={index} className="flex items-center justify-between p-3 rounded-lg hover:bg-muted/50 transition-colors">
                  <div className="flex-1">
                    <div className="flex items-center gap-2">
                      <span className="font-medium text-foreground">{holding.ticker}</span>
                      {pnlPercent > 0 ? (
                        <TrendingUp className="h-3 w-3 text-success" />
                      ) : pnlPercent < 0 ? (
                        <TrendingDown className="h-3 w-3 text-danger" />
                      ) : null}
                    </div>
                    <p className="text-xs text-muted-foreground">{holding.shares} shares</p>
                  </div>
                  
                  <div className="text-right">
                    <p className="text-sm font-medium text-foreground">
                      ${currentPrice.toFixed(2)}
                    </p>
                    <p className={`text-xs ${
                      pnlPercent > 0 ? "text-success" : 
                      pnlPercent < 0 ? "text-danger" : "text-muted-foreground"
                    }`}>
                      {pnlPercent > 0 ? "+" : ""}{pnlPercent.toFixed(2)}%
                    </p>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </CardContent>
    </Card>
  );
};

export default Portfolio;