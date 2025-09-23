# startup.py - Application startup tasks
import asyncio
import logging
from typing import List
from datetime import datetime, timezone

from ..data.price_adapter import PriceFetcherAdapter
from ..data.fetch import NewsAdapter
from ..data.universe import get_universe
from ..db.init_data import initialize_test_data

logger = logging.getLogger(__name__)

async def warm_price_cache():
    """Warm price cache for top universe tickers."""
    try:
        logger.info("Starting price cache warming...")

        # Get top tickers from universe
        universe = get_universe("default")
        top_tickers = universe[:20]  # Warm cache for top 20 tickers

        price_adapter = PriceFetcherAdapter()

        for ticker in top_tickers:
            try:
                df = price_adapter.load_single_df(ticker)
                if not df.empty:
                    logger.info(f"Warmed price cache for {ticker}: {len(df)} records")
                else:
                    logger.warning(f"No data available for {ticker}")
            except Exception as e:
                logger.error(f"Error warming cache for {ticker}: {e}")

        logger.info(f"Price cache warming completed for {len(top_tickers)} tickers")

    except Exception as e:
        logger.error(f"Error during price cache warming: {e}")

async def warm_news_cache():
    """Warm news cache with common financial topics."""
    try:
        logger.info("Starting news cache warming...")

        news_adapter = NewsAdapter()

        # Common financial topics to cache
        topics = [
            "federal reserve",
            "earnings",
            "stock market",
            "cryptocurrency",
            "inflation",
            "interest rates",
            "GDP",
            "unemployment"
        ]

        for topic in topics:
            try:
                news_items = news_adapter.get_latest_news(query=topic, limit=10)
                logger.info(f"Warmed news cache for '{topic}': {len(news_items)} articles")
            except Exception as e:
                logger.error(f"Error warming news cache for '{topic}': {e}")

        logger.info(f"News cache warming completed for {len(topics)} topics")

    except Exception as e:
        logger.error(f"Error during news cache warming: {e}")

async def startup_tasks():
    """Run all startup tasks."""
    logger.info("Starting application startup tasks...")

    start_time = datetime.now(timezone.utc)

    # Initialize test data first
    logger.info("Initializing test data...")
    initialize_test_data()

    # Run cache warming tasks in parallel
    await asyncio.gather(
        # Disabled for now, to reduce API calls during testing
        # warm_price_cache(),
        # warm_news_cache(),
        return_exceptions=True
    )

    end_time = datetime.now(timezone.utc)
    duration = (end_time - start_time).total_seconds()

    logger.info(f"Startup tasks completed in {duration:.2f} seconds")

def run_startup_tasks():
    """Synchronous wrapper for startup tasks."""
    try:
        asyncio.run(startup_tasks())
    except Exception as e:
        logger.error(f"Error running startup tasks: {e}")
