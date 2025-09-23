import { useState, useEffect } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Eye, Plus, Loader2 } from "lucide-react";
import { apiClient, UserContextResponse } from "@/lib/api";
import { useRefresh } from "@/contexts/RefreshContext";

interface WatchlistProps {
  userId: string;
}

const Watchlist = ({ userId }: WatchlistProps) => {
  const [userContext, setUserContext] = useState<UserContextResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const { refreshKey } = useRefresh();

  useEffect(() => {
    const fetchWatchlist = async () => {
      try {
        setLoading(true);
        // Fetch user context to get the actual watchlist
        const response = await apiClient.getUserContext(userId);
        
        if (response.success && response.data) {
          setUserContext(response.data);
          setError(null);
        } else {
          setError(response.error?.error || 'Failed to fetch watchlist data');
        }
      } catch (err) {
        setError('Network error while fetching watchlist data');
      } finally {
        setLoading(false);
      }
    };

    fetchWatchlist();
  }, [userId, refreshKey]);

  if (loading) {
    return (
      <Card>
        <CardHeader className="flex flex-row items-center justify-between">
          <CardTitle className="text-lg flex items-center gap-2">
            <Eye className="h-4 w-4" />
            Watchlist
          </CardTitle>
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
        <CardHeader className="flex flex-row items-center justify-between">
          <CardTitle className="text-lg flex items-center gap-2">
            <Eye className="h-4 w-4" />
            Watchlist
          </CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-destructive text-center text-sm">
            Error loading watchlist: {error}
          </p>
        </CardContent>
      </Card>
    );
  }

  const watchlistTickers = userContext?.watchlist || [];

  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between">
        <CardTitle className="text-lg flex items-center gap-2">
          <Eye className="h-4 w-4" />
          Watchlist
        </CardTitle>
        <Button size="sm" variant="outline" disabled>
          <Plus className="h-3 w-3 mr-1" />
          Add
        </Button>
      </CardHeader>
      <CardContent>
        {watchlistTickers.length === 0 ? (
          <p className="text-muted-foreground text-center text-sm">
            No stocks in your watchlist
          </p>
        ) : (
          <div className="space-y-3">
            {watchlistTickers.slice(0, 6).map((ticker, index) => (
              <div key={index} className="flex items-center justify-between p-3 rounded-lg hover:bg-muted/50 transition-colors">
                <div className="flex-1">
                  <span className="font-medium text-foreground">{ticker}</span>
                  <p className="text-xs text-muted-foreground truncate">Watching</p>
                </div>
                
                <div className="text-right">
                  <p className="text-sm font-medium text-foreground">
                    -
                  </p>
                  <p className="text-xs text-muted-foreground">
                    Monitoring
                  </p>
                </div>
              </div>
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  );
};

export default Watchlist;