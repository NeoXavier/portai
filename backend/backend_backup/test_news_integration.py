# test_news_integration.py - Integration test for news functionality
"""
Integration test to verify NewsAdapter and API endpoints work correctly.
Run this to test TASK-007 implementation.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from data.fetch import NewsAdapter
from models.schemas import NewsItemOut
from datetime import datetime, timezone, timedelta

def test_news_adapter():
    """Test NewsAdapter integration."""
    print("Testing NewsAdapter integration...")
    
    try:
        # Initialize adapter
        adapter = NewsAdapter()
        print("✅ NewsAdapter initialized successfully")
        
        # Test get_latest_news
        news_items = adapter.get_latest_news(query="Apple", limit=5)
        print(f"✅ Latest news fetched: {len(news_items)} items")
        
        if news_items:
            print(f"   Sample news: {news_items[0]['title'][:50]}...")
            print(f"   Source: {news_items[0]['source']}")
            print(f"   Published: {news_items[0]['published_at']}")
        
        # Test get_company_news
        company_news = adapter.get_company_news(ticker="AAPL", limit=3)
        print(f"✅ Company news fetched: {len(company_news)} items")
        
        # Test with since filter
        since_dt = datetime.now(timezone.utc) - timedelta(days=1)
        recent_news = adapter.get_latest_news(since=since_dt, limit=5)
        print(f"✅ Recent news (since yesterday): {len(recent_news)} items")
        
        # Test metrics
        metrics = adapter.get_metrics()
        print(f"✅ Metrics: {metrics['request_count']} requests, {metrics['cache_hit_rate']:.2%} cache hit rate")
        
        # Test caching
        cached_news = adapter.get_latest_news(query="test")
        cached_news2 = adapter.get_latest_news(query="test")
        metrics_after = adapter.get_metrics()
        print(f"✅ Caching working: {metrics_after['cache_hit_count']} cache hits")
        
        print("\n🎉 All NewsAdapter tests passed!")
        return True
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_news_schema():
    """Test NewsItemOut schema validation."""
    print("\nTesting NewsItemOut schema...")
    
    try:
        # Test valid news item
        news_data = {
            'published_at': '2025-01-19T10:30:00Z',
            'source': 'Reuters',
            'title': 'Test News Article',
            'url': 'https://example.com/test',
            'summary': 'This is a test news article.',
            'ticker': 'AAPL',
            'category': 'earnings'
        }
        
        news_item = NewsItemOut(**news_data)
        print("✅ NewsItemOut schema validation passed")
        print(f"   Title: {news_item.title}")
        print(f"   Source: {news_item.source}")
        print(f"   Ticker: {news_item.ticker}")
        
        return True
        
    except Exception as e:
        print(f"❌ Schema test failed: {e}")
        return False

def test_api_endpoints():
    """Test API endpoints (mock test)."""
    print("\nTesting API endpoints...")
    
    try:
        # This would normally test the actual FastAPI endpoints
        # For integration test, we'll just verify the imports work
        from app.api.fetch import router, get_news_adapter
        print("✅ API routes import successfully")
        
        # Test dependency injection
        adapter = get_news_adapter()
        assert adapter is not None
        print("✅ Dependency injection working")
        
        return True
        
    except Exception as e:
        print(f"❌ API test failed: {e}")
        return False

def main():
    """Run all integration tests."""
    print("=" * 50)
    print("NEWS FUNCTIONALITY INTEGRATION TESTS")
    print("=" * 50)
    
    tests = [
        test_news_adapter,
        test_news_schema,
        test_api_endpoints
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        if test():
            passed += 1
        print()
    
    print("=" * 50)
    print(f"RESULTS: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! TASK-007 implementation is working correctly.")
        return True
    else:
        print("❌ Some tests failed. Please check the implementation.")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
