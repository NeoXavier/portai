# routes.py - Main API routes
from fastapi import APIRouter

# Create main router
router = APIRouter(prefix="/api", tags=["Main API"])

# API v1 root endpoint
@router.get("/")
@router.options("/")
async def api_root():
    """API v1 root endpoint."""
    return {
        "message": "PortAI API v1",
        "version": "1.0.0",
        "endpoints": {
            "health": "/healthz",
            "health_data": "/api/health/data",
            "health_llm": "/api/health/llm",
            "health_metrics": "/api/health/metrics",
            "classify": "/api/classify",
            "predict": "/api/predict",
            "chat": "/api/chat",
            "news": "/api/news",
            "price": "/api/price/{ticker}",
            "fetch_prices": "/api/fetch/price/{ticker}",
            "fetch_news": "/api/fetch/news",
            "fetch_company_news": "/api/fetch/news/{ticker}",
            "shortlist": "/api/recommend/shortlist",
            "stock_recommend": "/api/recommend/stock/{ticker}",
            "portfolio_recommend": "/api/recommend/portfolio",
            "user_management": "/api/users/",
            "user_context": "/api/users/{user_id}/context",
            "user_portfolio": "/api/users/{user_id}/portfolio",
            "user_orders": "/api/users/{user_id}/orders",
            "docs": "/api/docs",
            "openapi": "/api/openapi.json"
        }
    }