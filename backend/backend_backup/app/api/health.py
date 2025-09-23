# health.py - Health check endpoints
from fastapi import APIRouter, Depends
from typing import Dict, Any, List
from datetime import datetime, timezone
import os
import sqlite3
import sys
import logging
from pathlib import Path

from ...data.price_adapter import PriceFetcherAdapter
from ...data.fetch import NewsAdapter
from ...services.user_service import UserService
from ...services.trading_service import TradingService
from ...services.llm_service import llm_service
from ...core.metrics import get_metrics_collector

# Create router
router = APIRouter(prefix="/api/health", tags=["Health Checks"])

logger = logging.getLogger(__name__)

# Initialize adapters for health checks
price_adapter = PriceFetcherAdapter()
news_adapter = NewsAdapter()
user_service = UserService()
trading_service = TradingService()

@router.get("/")
async def health_check() -> Dict[str, Any]:
    """
    Basic health check endpoint.
    
    Returns:
        Health status information
    """
    return {
        "status": "ok",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "version": "1.0.0",
        "environment": os.getenv("ENVIRONMENT", "development")
    }

@router.get("/data")
async def data_health_check() -> Dict[str, Any]:
    """
    Data providers and cache health check.
    
    Returns:
        Detailed health status of all data providers and caches
    """
    health_status = {
        "status": "ok",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "providers": {},
        "cache_status": {},
        "database_status": {}
    }
    
    # Check database connectivity
    try:
        # Use path relative to this file
        current_dir = Path(__file__).parent
        db_path = str(current_dir.parent.parent.parent / "db" / "portai.db")
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT 1")
        conn.close()
        health_status["database_status"]["sqlite"] = {
            "status": "ok",
            "message": "Database connection successful"
        }
    except Exception as e:
        health_status["status"] = "degraded"
        health_status["database_status"]["sqlite"] = {
            "status": "error",
            "message": f"Database connection failed: {str(e)}"
        }
    
    # Check price data provider
    try:
        # Try to get a test ticker
        test_df = price_adapter.load_single_df("AAPL")
        if not test_df.empty:
            health_status["providers"]["price_data"] = {
                "status": "ok",
                "message": "Price data provider working",
                "last_data_count": len(test_df)
            }
        else:
            health_status["providers"]["price_data"] = {
                "status": "warning",
                "message": "Price data provider responding but no data"
            }
    except Exception as e:
        health_status["status"] = "degraded"
        health_status["providers"]["price_data"] = {
            "status": "error",
            "message": f"Price data provider failed: {str(e)}"
        }
    
    # Check news provider
    try:
        test_news = news_adapter.get_latest_news(limit=1)
        health_status["providers"]["news_data"] = {
            "status": "ok",
            "message": "News provider working",
            "last_news_count": len(test_news)
        }
    except Exception as e:
        health_status["status"] = "degraded"
        health_status["providers"]["news_data"] = {
            "status": "error",
            "message": f"News provider failed: {str(e)}"
        }
    
    # Check cache status
    try:
        price_cache_status = getattr(price_adapter, 'cache_status', lambda: {"status": "unknown"})()
        health_status["cache_status"]["price_cache"] = price_cache_status
    except Exception as e:
        health_status["cache_status"]["price_cache"] = {
            "status": "error",
            "message": f"Price cache check failed: {str(e)}"
        }
    
    try:
        news_metrics = news_adapter.get_metrics()
        health_status["cache_status"]["news_cache"] = {
            "status": "ok",
            "request_count": news_metrics.get("request_count", 0),
            "cache_hit_rate": news_metrics.get("cache_hit_rate", 0),
            "memory_cache_size": news_metrics.get("memory_cache_size", 0)
        }
    except Exception as e:
        health_status["cache_status"]["news_cache"] = {
            "status": "error",
            "message": f"News cache check failed: {str(e)}"
        }
    
    # Check user service
    try:
        # Try to get a test user (should return None for non-existent user)
        test_user = user_service.users_repo.get_user("test_health_check_user")
        health_status["providers"]["user_service"] = {
            "status": "ok",
            "message": "User service responding"
        }
    except Exception as e:
        health_status["status"] = "degraded"
        health_status["providers"]["user_service"] = {
            "status": "error",
            "message": f"User service failed: {str(e)}"
        }
    
    # Check trading service
    try:
        # Try to get order history for non-existent user (should return empty list)
        test_orders = trading_service.get_order_history("test_health_check_user", limit=1)
        health_status["providers"]["trading_service"] = {
            "status": "ok",
            "message": "Trading service responding"
        }
    except Exception as e:
        health_status["status"] = "degraded"
        health_status["providers"]["trading_service"] = {
            "status": "error",
            "message": f"Trading service failed: {str(e)}"
        }
    
    return health_status

@router.get("/detailed")
async def detailed_health_check() -> Dict[str, Any]:
    """
    Detailed health check with more comprehensive information.
    
    Returns:
        Detailed health status including system metrics
    """
    import psutil
    import sys
    
    health_status = {
        "status": "ok",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "system": {
            "python_version": sys.version,
            "cpu_percent": psutil.cpu_percent(),
            "memory_percent": psutil.virtual_memory().percent,
            "disk_usage_percent": psutil.disk_usage('/').percent
        },
        "environment": {
            "environment": os.getenv("ENVIRONMENT", "development"),
            "debug": os.getenv("DEBUG", "false").lower() == "true",
            "cors_origins": os.getenv("CORS_ORIGINS", "not_set")
        },
        "database": {},
        "services": {}
    }
    
    # Database detailed check
    try:
        # Use path relative to this file
        current_dir = Path(__file__).parent
        db_path = str(current_dir.parent.parent.parent / "db" / "portai.db")
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Get table counts
        tables = ['users', 'portfolio_positions', 'portfolio_tx', 'historical_prices', 'news_cache']
        table_counts = {}
        
        for table in tables:
            try:
                cursor.execute(f"SELECT COUNT(*) FROM {table}")
                count = cursor.fetchone()[0]
                table_counts[table] = count
            except sqlite3.OperationalError:
                table_counts[table] = "table_not_found"
        
        conn.close()
        
        health_status["database"] = {
            "status": "ok",
            "connection": "successful",
            "table_counts": table_counts
        }
        
    except Exception as e:
        health_status["status"] = "degraded"
        health_status["database"] = {
            "status": "error",
            "connection": "failed",
            "error": str(e)
        }
    
    # Service detailed checks
    services = {
        "price_adapter": price_adapter,
        "news_adapter": news_adapter,
        "user_service": user_service,
        "trading_service": trading_service
    }
    
    for service_name, service in services.items():
        try:
            # Basic service check
            health_status["services"][service_name] = {
                "status": "ok",
                "class": service.__class__.__name__,
                "module": service.__class__.__module__
            }
            
            # Add service-specific metrics if available
            if hasattr(service, 'get_metrics'):
                metrics = service.get_metrics()
                health_status["services"][service_name]["metrics"] = metrics
                
        except Exception as e:
            health_status["services"][service_name] = {
                "status": "error",
                "error": str(e)
            }
    
    return health_status

@router.get("/llm")
async def get_llm_health():
    """
    Provides health status of the Ollama LLM service.
    
    Returns:
        LLM service health information including provider, model, and status
    """
    try:
        health_status = llm_service.health_check()
        
        # Return appropriate HTTP status code based on health
        if health_status["status"] == "ok":
            return health_status
        else:
            # Return 503 for service unavailable
            from fastapi import HTTPException
            raise HTTPException(status_code=503, detail=health_status)
            
    except Exception as e:
        logger.error(f"Error checking LLM health: {e}")
        # Return 503 for any unexpected errors
        from fastapi import HTTPException
        raise HTTPException(
            status_code=503, 
            detail={
                "provider": "ollama",
                "model": llm_service.model,
                "status": "error",
                "error": f"Health check failed: {str(e)}",
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
        )

@router.get("/metrics")
async def get_metrics():
    """
    Provides LLM and chat operation metrics.
    
    Returns:
        Metrics including call counts, error rates, and latency statistics
    """
    try:
        metrics_collector = get_metrics_collector()
        metrics = metrics_collector.get_metrics()
        
        # Add additional system metrics
        metrics.update({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "uptime_seconds": None,  # Could add uptime tracking
            "system_info": {
                "python_version": sys.version,
                "environment": os.getenv("ENVIRONMENT", "development")
            }
        })
        
        return metrics
        
    except Exception as e:
        logger.error(f"Error retrieving metrics: {e}")
        from fastapi import HTTPException
        raise HTTPException(
            status_code=500,
            detail={
                "error": "Failed to retrieve metrics",
                "message": str(e),
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
        )
