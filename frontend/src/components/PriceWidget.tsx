import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Loader2, TrendingUp, TrendingDown, AlertCircle } from "lucide-react";

interface PriceWidgetProps {
  ticker: string;
  price?: number;
  change?: number;
  changePercent?: number;
  volume?: number;
  loading?: boolean;
  error?: string;
}

const PriceWidget = ({
  ticker,
  price,
  change = 0,
  changePercent = 0,
  volume,
  loading = false,
  error
}: PriceWidgetProps) => {
  if (loading) {
    return (
      <div className="flex items-center gap-2 p-3 bg-muted rounded-lg">
        <Loader2 className="h-4 w-4 animate-spin" />
        <span className="text-sm">Loading price data for {ticker}...</span>
      </div>
    );
  }

  if (error) {
    return (
      <Alert className="mt-2">
        <AlertCircle className="h-4 w-4" />
        <AlertDescription>
          Error loading price data for {ticker}: {error}
        </AlertDescription>
      </Alert>
    );
  }

  if (price === undefined || price === null) {
    return (
      <Alert className="mt-2">
        <AlertCircle className="h-4 w-4" />
        <AlertDescription>
          No price data available for {ticker}
        </AlertDescription>
      </Alert>
    );
  }

  const isPositive = change >= 0;
  const TrendIcon = isPositive ? TrendingUp : TrendingDown;
  const trendColor = isPositive ? "text-green-600" : "text-red-600";

  return (
    <Card className="mt-3" data-testid="price-widget">
      <CardHeader className="pb-2">
        <CardTitle className="flex items-center justify-between">
          <span className="text-lg">{ticker}</span>
          <Badge variant={isPositive ? "default" : "destructive"} className="flex items-center gap-1">
            <TrendIcon className="h-3 w-3" />
            {changePercent >= 0 ? '+' : ''}{changePercent.toFixed(2)}%
          </Badge>
        </CardTitle>
      </CardHeader>
      <CardContent className="pt-0">
        <div className="space-y-2">
          <div className="flex items-baseline justify-between">
            <span className="text-3xl font-bold">${price.toFixed(2)}</span>
            <span className={`text-lg font-semibold ${trendColor}`}>
              {isPositive ? '+' : ''}${change.toFixed(2)}
            </span>
          </div>
          {volume && (
            <div className="text-sm text-muted-foreground">
              Volume: {volume.toLocaleString()}
            </div>
          )}
        </div>
      </CardContent>
    </Card>
  );
};

export default PriceWidget;
