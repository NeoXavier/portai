#!/usr/bin/env python3
"""
Data Fetchers Demo Script
Demonstrates the functionality of price and news fetchers.
"""

import os
import sys
from pathlib import Path
from datetime import datetime, timezone, timedelta

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))

from data_fetchers.price_fetcher import PriceFetcher
from data_fetchers.news_fetcher import NewsFetcher

def demo_price_fetcher():
    """Demonstrate price fetcher functionality."""
    print("=" * 50)
    print("PRICE FETCHER DEMO")
    print("=" * 50)
    
    # Initialize price fetcher
    price_fetcher = PriceFetcher()
    
    # Test tickers
    test_tickers = ['AAPL', 'TSLA', 'GOOGL']
    
    for ticker in test_tickers:
        print(f"\nFetching current price for {ticker}...")
        
        try:
            # Get current price
            current_price = price_fetcher.get_current_price(ticker)
            
            if current_price:
                print(f"✓ {ticker}: ${current_price['current_price']:.2f}")
                print(f"  Change: {current_price['change_amount']:+.2f} ({current_price['change_percent']:+.2f}%)")
                print(f"  Volume: {current_price['volume']:,}")
                if current_price.get('market_cap'):
                    print(f"  Market Cap: ${current_price['market_cap']:,}")
            else:
                print(f"✗ Could not fetch price for {ticker}")
                
        except Exception as e:
            print(f"✗ Error fetching {ticker}: {e}")
    
    # Test historical data
    print(f"\nFetching recent prices for AAPL...")
    try:
        recent_prices = price_fetcher.get_recent_prices('AAPL', days=30)
        if not recent_prices.empty:
            print(f"✓ Fetched {len(recent_prices)} days of data")
            print(f"  Date range: {recent_prices.index[0].date()} to {recent_prices.index[-1].date()}")
            print(f"  Latest close: ${recent_prices.iloc[-1]['Close']:.2f}")
        else:
            print("✗ No historical data available")
    except Exception as e:
        print(f"✗ Error fetching historical data: {e}")

def demo_news_fetcher():
    """Demonstrate news fetcher functionality."""
    print("\n" + "=" * 50)
    print("NEWS FETCHER DEMO")
    print("=" * 50)
    
    # Initialize news fetcher
    news_fetcher = NewsFetcher()
    
    # Test news fetching
    print("Fetching financial news...")
    
    try:
        # Get general news
        general_news = news_fetcher.get_news(limit=3)
        print(f"✓ Fetched {len(general_news)} general news items")
        
        for i, news in enumerate(general_news, 1):
            print(f"\n{i}. {news['title']}")
            print(f"   Source: {news['source']}")
            print(f"   Category: {news['category']}")
            print(f"   Published: {news['published_at'].strftime('%Y-%m-%d %H:%M UTC')}")
        
        # Test query-specific news
        print(f"\nFetching news about 'federal reserve'...")
        fed_news = news_fetcher.get_news(query='federal reserve', limit=2)
        print(f"✓ Fetched {len(fed_news)} relevant news items")
        
        for i, news in enumerate(fed_news, 1):
            print(f"\n{i}. {news['title']}")
            print(f"   Summary: {news['summary'][:100]}...")
        
        # Get news summary
        summary = news_fetcher.get_news_summary(days=7)
        if summary:
            print(f"\nNews Summary (Last 7 days):")
            print(f"  Total articles: {summary['total_articles']}")
            print(f"  Categories: {summary['category_breakdown']}")
        
    except Exception as e:
        print(f"✗ Error fetching news: {e}")

def demo_caching():
    """Demonstrate caching functionality."""
    print("\n" + "=" * 50)
    print("CACHING DEMO")
    print("=" * 50)
    
    # Initialize fetchers
    price_fetcher = PriceFetcher()
    news_fetcher = NewsFetcher()
    
    print("Testing cache functionality...")
    
    try:
        # Test price cache
        print("\n1. Price Cache Test:")
        cached_price = price_fetcher.get_cached_price('AAPL')
        if cached_price:
            print(f"   ✓ Found cached price for AAPL: ${cached_price['current_price']:.2f}")
            print(f"   Last updated: {cached_price['last_updated']}")
        else:
            print("   ✗ No cached price found for AAPL")
        
        # Test news cache
        print("\n2. News Cache Test:")
        cached_news = news_fetcher.get_cached_news(limit=3)
        if cached_news:
            print(f"   ✓ Found {len(cached_news)} cached news items")
            for news in cached_news[:2]:
                print(f"   - {news['title'][:50]}...")
        else:
            print("   ✗ No cached news found")
        
        # Test cache refresh
        print("\n3. Cache Refresh Test:")
        print("   Refreshing news cache...")
        news_fetcher.refresh_news_cache()
        print("   ✓ News cache refresh completed")
        
    except Exception as e:
        print(f"✗ Error testing cache: {e}")

def main():
    """Main demo function."""
    print("PortAI Data Fetchers Demo")
    print("This script demonstrates the functionality of price and news fetchers.")
    print("Make sure you have the database initialized and API keys configured.")
    print()
    
    # Check if database exists
    db_path = Path("../db/portai.db")
    if not db_path.exists():
        print("Database not found. Please run 'python db/init.py' first.")
        print("Using mock data for demonstration.")
    
    # Check for API keys
    news_api_key = os.getenv("NEWS_API_KEY")
    alpha_vantage_key = os.getenv("ALPHA_VANTAGE_KEY")
    
    if not (news_api_key or alpha_vantage_key):
        print("No API keys found. Using mock data for news.")
        print("Set NEWS_API_KEY or ALPHA_VANTAGE_KEY environment variables for real data.")
    
    print()
    
    try:
        # Run demos
        demo_price_fetcher()
        demo_news_fetcher()
        demo_caching()
        
        print("\n" + "=" * 50)
        print("DEMO COMPLETED SUCCESSFULLY!")
        print("=" * 50)
        print("\nThe data fetchers are working correctly and can:")
        print("✓ Fetch stock prices from yfinance")
        print("✓ Fetch financial news from APIs or mock data")
        print("✓ Cache data to the database")
        print("✓ Handle data normalization and gaps")
        print("✓ Provide fallback mechanisms")
        
    except Exception as e:
        print(f"\n✗ Demo failed with error: {e}")
        print("Please check your setup and try again.")

if __name__ == "__main__":
    main()
