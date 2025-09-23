import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Loader2, AlertCircle, TrendingUp } from "lucide-react";

interface ShortlistRecommendation {
  ticker: string;
  score: number;
  recommendation: string;
  reasoning?: string;
}

interface ShortlistWidgetProps {
  recommendations: ShortlistRecommendation[];
  loading?: boolean;
  error?: string;
  maxRecommendations?: number;
}

const ShortlistWidget = ({
  recommendations,
  loading = false,
  error,
  maxRecommendations = 3
}: ShortlistWidgetProps) => {
  if (loading) {
    return (
      <div className="flex items-center gap-2 p-3 bg-muted rounded-lg mt-3">
        <Loader2 className="h-4 w-4 animate-spin" />
        <span className="text-sm">Loading shortlist recommendations...</span>
      </div>
    );
  }

  if (error) {
    return (
      <Alert className="mt-3">
        <AlertCircle className="h-4 w-4" />
        <AlertDescription>
          Error loading shortlist: {error}
        </AlertDescription>
      </Alert>
    );
  }

  if (recommendations.length === 0) {
    return (
      <Card className="mt-3">
        <CardContent className="p-4">
          <p className="text-sm text-muted-foreground text-center">
            No shortlist recommendations available.
          </p>
        </CardContent>
      </Card>
    );
  }

  const displayRecommendations = recommendations.slice(0, maxRecommendations);

  // Sort by score in descending order
  const sortedRecommendations = [...displayRecommendations].sort((a, b) => b.score - a.score);

  return (
    <Card className="mt-3" data-testid="shortlist-widget">
      <CardHeader className="pb-3">
        <CardTitle className="text-base flex items-center gap-2">
          <TrendingUp className="h-4 w-4" />
          Top Stock Picks
        </CardTitle>
      </CardHeader>
      <CardContent className="pt-0 space-y-3">
        {sortedRecommendations.map((rec, index) => (
          <div
            key={index}
            className="p-3 bg-muted/50 rounded-lg border hover:bg-muted/70 transition-colors"
          >
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <span className="font-semibold text-lg">{rec.ticker}</span>
                  <Badge variant="secondary" className="text-xs">
                    #{index + 1}
                  </Badge>
                </div>
                <Badge 
                  variant={rec.score >= 0.8 ? "default" : rec.score >= 0.6 ? "secondary" : "outline"}
                  className="text-xs"
                >
                  Score: {rec.score.toFixed(2)}
                </Badge>
              </div>
              
              <p className="text-sm font-medium text-foreground">
                {rec.recommendation}
              </p>
              
              {rec.reasoning && (
                <p className="text-xs text-muted-foreground line-clamp-2">
                  {rec.reasoning}
                </p>
              )}
            </div>
          </div>
        ))}
      </CardContent>
    </Card>
  );
};

export default ShortlistWidget;
