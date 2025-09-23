import { useState, useEffect } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { TrendingUp, TrendingDown, Loader2 } from "lucide-react";
import { apiClient, PortfolioSummary } from "@/lib/api";
import { useRefresh } from "@/contexts/RefreshContext";

interface FinancialSummaryProps {
  userId: string;
}

const FinancialSummary = ({ userId }: FinancialSummaryProps) => {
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

  // Calculate portfolio summary data
  const calculateSummaryData = () => {
    if (!portfolio || portfolio.total_value === undefined || portfolio.total_value === null) {
      return [
        { title: "Equity", value: "$0.00", trend: "neutral" },
        { title: "Number of Positions Held", value: "0", subtitle: "Active positions" },
        { title: "Top Stock", value: "N/A", subtitle: "No positions" },
        { title: "Worst Stock", value: "N/A", subtitle: "No positions" }
      ];
    }

    const holdings = portfolio.holdings || [];
    const totalEquity = portfolio.total_value || 0;
    const positionCount = portfolio.total_positions || holdings.length;

    // Find top and worst performing stocks
    let topStock = { ticker: "N/A", pnlPercent: 0 };
    let worstStock = { ticker: "N/A", pnlPercent: 0 };

    if (holdings.length > 0) {
      const sortedByPnl = holdings
        .filter(holding => holding && holding.ticker && holding.unrealized_pnl_percent !== undefined)
        .sort((a, b) => (b.unrealized_pnl_percent || 0) - (a.unrealized_pnl_percent || 0));
      
      if (sortedByPnl.length > 0) {
        topStock = { 
          ticker: sortedByPnl[0].ticker, 
          pnlPercent: sortedByPnl[0].unrealized_pnl_percent || 0 
        };
        worstStock = { 
          ticker: sortedByPnl[sortedByPnl.length - 1].ticker, 
          pnlPercent: sortedByPnl[sortedByPnl.length - 1].unrealized_pnl_percent || 0 
        };
      }
    }

    return [
      {
        title: "Equity",
        value: `$${totalEquity.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`,
        trend: "neutral"
      },
      {
        title: "Number of Positions Held",
        value: positionCount.toString(),
        subtitle: "Active positions"
      },
      {
        title: "Top Stock",
        value: topStock.ticker,
        subtitle: topStock.pnlPercent >= 0 ? `+${topStock.pnlPercent.toFixed(1)}%` : `${topStock.pnlPercent.toFixed(1)}%`,
        trend: topStock.pnlPercent >= 0 ? "up" : "down"
      },
      {
        title: "Worst Stock",
        value: worstStock.ticker,
        subtitle: worstStock.pnlPercent >= 0 ? `+${worstStock.pnlPercent.toFixed(1)}%` : `${worstStock.pnlPercent.toFixed(1)}%`,
        trend: worstStock.pnlPercent >= 0 ? "up" : "down"
      }
    ];
  };

  if (loading) {
    return (
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 p-6">
        {[1, 2, 3, 4].map((index) => (
          <Card key={index} className="hover:shadow-md transition-shadow">
            <CardHeader className="pb-3">
              <CardTitle className="text-sm font-medium text-muted-foreground">
                Loading...
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="flex items-center justify-center h-16">
                <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
              </div>
            </CardContent>
          </Card>
        ))}
      </div>
    );
  }

  if (error) {
    return (
      <div className="p-6">
        <Card className="border-destructive">
          <CardContent className="pt-6">
            <p className="text-destructive text-center">
              Error loading portfolio data: {error}
            </p>
          </CardContent>
        </Card>
      </div>
    );
  }

  // Only calculate summary data when we have portfolio data
  const summaryData = calculateSummaryData();

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 p-6">
      {summaryData.map((item, index) => (
        <Card key={index} className="hover:shadow-md transition-shadow">
          <CardHeader className="pb-3">
            <CardTitle className="text-sm font-medium text-muted-foreground">
              {item.title}
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex items-center justify-between">
              <div>
                <p className="text-2xl font-bold text-foreground">{item.value}</p>
                {item.subtitle && (
                  <div className="flex items-center gap-1 mt-1">
                    {item.trend === "up" && <TrendingUp className="h-3 w-3 text-success" />}
                    {item.trend === "down" && <TrendingDown className="h-3 w-3 text-danger" />}
                    <p className={`text-xs ${
                      item.trend === "up" ? "text-success" : 
                      item.trend === "down" ? "text-danger" : "text-muted-foreground"
                    }`}>
                      {item.subtitle}
                    </p>
                  </div>
                )}
              </div>
            </div>
          </CardContent>
        </Card>
      ))}
    </div>
  );
};

export default FinancialSummary;