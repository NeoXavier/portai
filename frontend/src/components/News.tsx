import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Newspaper, ExternalLink } from "lucide-react";

const News = () => {
  const newsItems = [
    {
      title: "Fed Signals Potential Rate Cut in Next Meeting",
      source: "Financial Times",
      time: "2 hours ago",
      summary: "Federal Reserve officials hint at monetary policy adjustments amid inflation concerns."
    },
    {
      title: "Tech Stocks Rally on Strong Earnings Reports",
      source: "Wall Street Journal", 
      time: "4 hours ago",
      summary: "Major technology companies exceed quarterly expectations, driving market optimism."
    },
    {
      title: "Oil Prices Surge Following Supply Chain Disruptions",
      source: "Reuters",
      time: "6 hours ago", 
      summary: "Crude oil futures climb as geopolitical tensions affect global supply chains."
    },
    {
      title: "Cryptocurrency Markets Show Signs of Recovery",
      source: "Bloomberg",
      time: "8 hours ago",
      summary: "Bitcoin and major altcoins gain momentum after weeks of volatility."
    }
  ];

  return (
    <Card className="h-full">
      <CardHeader>
        <CardTitle className="text-lg flex items-center gap-2">
          <Newspaper className="h-4 w-4" />
          Latest News
        </CardTitle>
      </CardHeader>
      <CardContent>
        <div className="space-y-4">
          {newsItems.map((news, index) => (
            <div key={index} className="p-3 rounded-lg border border-border hover:bg-muted/50 transition-colors group cursor-pointer">
              <div className="flex items-start justify-between gap-2">
                <div className="flex-1">
                  <h4 className="font-medium text-foreground text-sm leading-snug group-hover:text-primary transition-colors">
                    {news.title}
                  </h4>
                  <p className="text-xs text-muted-foreground mt-1 line-clamp-2">
                    {news.summary}
                  </p>
                  <div className="flex items-center justify-between mt-2">
                    <span className="text-xs text-muted-foreground">{news.source}</span>
                    <span className="text-xs text-muted-foreground">{news.time}</span>
                  </div>
                </div>
                <ExternalLink className="h-3 w-3 text-muted-foreground opacity-0 group-hover:opacity-100 transition-opacity flex-shrink-0" />
              </div>
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  );
};

export default News;