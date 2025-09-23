import { useState } from "react";
import { Link } from "react-router-dom";
import Header from "@/components/Header";
import FinancialSummary from "@/components/FinancialSummary";
import ChatView from "@/components/ChatView";
import Portfolio from "@/components/Portfolio";
import Watchlist from "@/components/Watchlist";
import News from "@/components/News";
import { Button } from "@/components/ui/button";
import { ChatResponse } from "@/lib/api";
import { createRouteHandler } from "@/lib/routeHandler";

const Dashboard = () => {
  // TODO: Get from authentication context
  const userId = "test_user";
  
  const [activeRoute, setActiveRoute] = useState<string | null>(null);

  // Route handler context for chat responses
  const routeHandlerContext = {
    showPriceWidget: (ticker: string, facts?: string) => {
      console.log(`Show price widget for ${ticker}:`, facts);
      setActiveRoute(`price:${ticker}`);
      // TODO: Implement price widget display
    },
    
    showNews: (facts?: string) => {
      console.log('Show news:', facts);
      setActiveRoute('news');
      // TODO: Refresh news component
    },
    
    showShortlist: (facts?: string) => {
      console.log('Show shortlist:', facts);
      setActiveRoute('shortlist');
      // TODO: Implement shortlist view
    },
    
    showStockRecommendation: (ticker: string, facts?: string) => {
      console.log(`Show stock recommendation for ${ticker}:`, facts);
      setActiveRoute(`recommendation:${ticker}`);
      // TODO: Implement stock recommendation display
    },
    
    showPortfolioRecommendation: (facts?: string) => {
      console.log('Show portfolio recommendation:', facts);
      setActiveRoute('portfolio-recommendation');
      // TODO: Implement portfolio recommendation display
    },
    
    refreshPortfolio: (userId: string) => {
      console.log(`Refresh portfolio for ${userId}`);
      setActiveRoute(`portfolio:${userId}`);
      // TODO: Refresh portfolio data
    },
    
    executeTrade: (userId: string, ticker: string, action: string) => {
      console.log(`Execute trade: ${action} ${ticker} for ${userId}`);
      setActiveRoute(`trade:${userId}:${ticker}:${action}`);
      // TODO: Implement trade dialog
    },
    
    placeOrder: (userId: string, orderData: any) => {
      console.log(`Place order for ${userId}:`, orderData);
      setActiveRoute(`order:${userId}`);
      // TODO: Implement order dialog
    }
  };

  const routeHandler = createRouteHandler(routeHandlerContext);

  const handleChatRouteHint = (response: ChatResponse) => {
    routeHandler.handleRouteHint(response);
  };

  return (
    <div className="min-h-screen bg-background">
      <Header userId={userId} />
      <div className="relative">
        <FinancialSummary userId={userId} />
        <div className="absolute top-4 right-4">
          <Link to="/portfolio">
            <Button variant="outline">
              View Full Portfolio
            </Button>
          </Link>
        </div>
      </div>
      
      <div className="p-6 pt-0">
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 h-[600px]">
                 {/* ChatView takes up left side */}
                 <div className="lg:col-span-1">
                   <ChatView 
                     userId={userId}
                   />
                 </div>
          
          {/* Right side with portfolio, watchlist, and news */}
          <div className="lg:col-span-2 grid grid-rows-2 gap-6">
            {/* Top row: Portfolio and Watchlist */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <Portfolio userId={userId} />
              <Watchlist userId={userId} />
            </div>
            
            {/* Bottom row: News */}
            <News />
          </div>
        </div>
        
        {/* Route indicator for debugging */}
        {activeRoute && (
          <div className="mt-4 p-2 bg-muted rounded text-sm text-muted-foreground">
            Active route: {activeRoute}
          </div>
        )}
      </div>
    </div>
  );
};

export default Dashboard;