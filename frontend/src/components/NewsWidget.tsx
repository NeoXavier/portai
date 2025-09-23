import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Loader2, AlertCircle, ExternalLink } from "lucide-react";
import { NewsItemOut } from "@/lib/api";

interface NewsWidgetProps {
  ticker?: string;
  articles: NewsItemOut[];
  loading?: boolean;
  error?: string;
  maxArticles?: number;
}

const NewsWidget = ({
  ticker,
  articles,
  loading = false,
  error,
  maxArticles = 3
}: NewsWidgetProps) => {
  if (loading) {
    return (
      <div className="flex items-center gap-2 p-3 bg-muted rounded-lg mt-3">
        <Loader2 className="h-4 w-4 animate-spin" />
        <span className="text-sm">
          Loading {ticker ? `${ticker} ` : ''}news...
        </span>
      </div>
    );
  }

  if (error) {
    return (
      <Alert className="mt-3">
        <AlertCircle className="h-4 w-4" />
        <AlertDescription>
          Error loading {ticker ? `${ticker} ` : ''}news: {error}
        </AlertDescription>
      </Alert>
    );
  }

  if (articles.length === 0) {
    return (
      <Card className="mt-3">
        <CardContent className="p-4">
          <p className="text-sm text-muted-foreground text-center">
            No {ticker ? `${ticker} ` : ''}news articles found.
          </p>
        </CardContent>
      </Card>
    );
  }

  const displayArticles = articles.slice(0, maxArticles);

  return (
    <Card className="mt-3" data-testid="news-widget">
      <CardHeader className="pb-3">
        <CardTitle className="text-base">
          {ticker ? `${ticker} News` : 'Latest News'}
        </CardTitle>
      </CardHeader>
      <CardContent className="pt-0 space-y-3">
        {displayArticles.map((article, index) => (
          <div
            key={index}
            className="p-3 bg-muted/50 rounded-lg border hover:bg-muted/70 transition-colors"
          >
            <div className="space-y-2">
              <h4 className="font-medium text-sm line-clamp-2 leading-tight">
                {article.title}
              </h4>
              {article.description && (
                <p className="text-xs text-muted-foreground line-clamp-2 leading-relaxed">
                  {article.description}
                </p>
              )}
              <div className="flex items-center justify-between text-xs text-muted-foreground">
                <span className="font-medium">{article.source}</span>
                <div className="flex items-center gap-2">
                  <span>
                    {new Date(article.published_at).toLocaleDateString()}
                  </span>
                  {article.url && (
                    <a
                      href={article.url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="hover:text-primary transition-colors"
                    >
                      <ExternalLink className="h-3 w-3" />
                    </a>
                  )}
                </div>
              </div>
            </div>
          </div>
        ))}
      </CardContent>
    </Card>
  );
};

export default NewsWidget;
