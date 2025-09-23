# recommend.py - Recommendation endpoints
from fastapi import APIRouter, HTTPException, Depends
from typing import Optional, List, Dict
from ...services.recommender_service import RecommenderService
from ...services.user_service import UserService
from ...models.responses import StockRecommendation, ShortlistResponse, PortfolioRecommendation
from ...models.schemas import UserContextRequest

# Create router
router = APIRouter(prefix="/api/recommend", tags=["Recommendations"])

# Initialize services
recommender = RecommenderService(model=None, thr=0.5)
user_service = UserService()

# Dependency injection
def get_recommender_service() -> RecommenderService:
    """Get recommender service dependency."""
    return recommender

def get_user_service() -> UserService:
    """Get user service dependency."""
    return user_service

@router.post("/stock/{ticker}", response_model=StockRecommendation)
async def recommend_stock(
    ticker: str,
    user_context: Optional[UserContextRequest] = None,
    recommender_svc: RecommenderService = Depends(get_recommender_service),
    user_svc: UserService = Depends(get_user_service)
):
    """
    Get stock recommendation for a specific ticker.
    
    Args:
        ticker: Stock ticker symbol
        user_context: Optional user context for personalized recommendations
        recommender_svc: Recommender service dependency
        user_svc: User service dependency
        
    Returns:
        Stock recommendation with action, probability, and rationale
    """
    try:
        # Load user context if provided
        user = None
        if user_context:
            user = user_svc.load_user_context(user_context.user_id)
            if not user:
                raise HTTPException(status_code=404, detail="User not found")
        
        # Get recommendation from service
        plan = recommender_svc.stock_recommend(ticker, user=user)
        
        # Convert to response model
        return StockRecommendation(
            ticker=plan.ticker,
            action=plan.action,
            probability=plan.meta_proba,
            reason=plan.reason,
            entry=plan.entry,
            tp=plan.tp,
            sl=plan.sl,
            features=plan.features
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting recommendation: {str(e)}")

@router.get("/shortlist", response_model=ShortlistResponse)
async def get_shortlist(
    limit: int = 5,
    recommender_svc: RecommenderService = Depends(get_recommender_service)
):
    """
    Get shortlist of recommended stocks.
    
    Args:
        limit: Number of stocks to return
        recommender_svc: Recommender service dependency
        
    Returns:
        List of stock recommendations
    """
    try:
        # Get shortlist from service
        shortlist_data = recommender_svc.shortlist(shortlist_n=limit)
        
        # Convert to response format
        recommendations = []
        if "shortlist" in shortlist_data:
            for item in shortlist_data["shortlist"]:
                ticker = item.get("ticker", "")
                if ticker:
                    try:
                        plan = recommender_svc.stock_recommend(ticker)
                        recommendations.append(StockRecommendation(
                            ticker=plan.ticker,
                            action=plan.action,
                            probability=plan.meta_proba,
                            reason=plan.reason,
                            entry=plan.entry,
                            tp=plan.tp,
                            sl=plan.sl,
                            features=plan.features
                        ))
                    except Exception as e:
                        # Skip tickers that fail
                        continue
        
        return ShortlistResponse(items=recommendations)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting shortlist: {str(e)}")

@router.post("/portfolio", response_model=PortfolioRecommendation)
async def recommend_portfolio(
    user_context: UserContextRequest,
    recommender_svc: RecommenderService = Depends(get_recommender_service),
    user_svc: UserService = Depends(get_user_service)
):
    """
    Get portfolio recommendations.
    
    Args:
        user_context: User context for personalized recommendations
        recommender_svc: Recommender service dependency
        user_svc: User service dependency
        
    Returns:
        Portfolio recommendations
    """
    try:
        # Load user context
        user = user_svc.load_user_context(user_context.user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        # Use provided equity if specified, otherwise use user's equity
        equity = user_context.equity if user_context.equity else user.equity
        
        # Use provided holdings if specified, otherwise use user's holdings
        holdings = {}
        if user_context.holdings:
            holdings = user_context.holdings
        else:
            holdings = {ticker: pos.shares for ticker, pos in user.holdings.items()}
        
        # Use provided watchlist if specified, otherwise use user's watchlist
        watchlist = user_context.watchlist if user_context.watchlist else user.watchlist
        
        # Get portfolio recommendations
        recommendations = recommender_svc.portfolio_recommend(
            holdings=holdings,
            watchlist=watchlist,
            equity=equity,
            user=user
        )
        
        # Convert to response format
        all_recommendations = []
        for category, plans in recommendations.items():
            for plan in plans:
                all_recommendations.append(StockRecommendation(
                    ticker=plan.ticker,
                    action=plan.action,
                    probability=plan.meta_proba,
                    reason=plan.reason,
                    entry=plan.entry,
                    tp=plan.tp,
                    sl=plan.sl,
                    features=plan.features
                ))
        
        return PortfolioRecommendation(proposed_trades=all_recommendations)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting portfolio recommendations: {str(e)}")
