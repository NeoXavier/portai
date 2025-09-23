# test_news_adapter.py - Unit tests for NewsAdapter
import pytest
import sys
import os
from unittest.mock import Mock, patch
from datetime import datetime, timezone, timedelta

# Add backend to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data.fetch import NewsAdapter

class TestNewsAdapter:
    """Test cases for NewsAdapter."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.mock_news_fetcher = Mock()
        
        # Sample news data
        self.sample_news_items = [
            {
                'title': 'Apple Reports Strong Q4 Earnings',
                'summary': 'Apple Inc. reported better-than-expected quarterly results.',
                'source': 'Reuters',
                'published_at': '2025-01-19T10:30:00Z',
                'url': 'https://example.com/apple-earnings',
                'category': 'earnings'
            },
            {
                'title': 'Federal Reserve Hints at Rate Cut',
                'summary': 'Fed officials suggest potential monetary policy adjustments.',
                'source': 'Bloomberg',
                'published_at': '2025-01-19T09:15:00Z',
                'url': 'https://example.com/fed-news',
                'category': 'economy'
            }
        ]
        
        self.mock_news_fetcher.get_news.return_value = self.sample_news_items
        
        # Create adapter with mocked fetcher
        with patch('data.fetch.NewsFetcher') as mock_fetcher_class:
            mock_fetcher_class.return_value = self.mock_news_fetcher
            self.adapter = NewsAdapter()
    
    def test_init(self):
        """Test adapter initialization."""
        assert self.adapter.news_fetcher is not None
        assert self.adapter.cache_url is None
        assert self.adapter.request_count == 0
        assert self.adapter.cache_hit_count == 0
        assert self.adapter.error_count == 0
    
    def test_get_latest_news_basic(self):
        """Test basic latest news fetching."""
        result = self.adapter.get_latest_news()
        
        assert len(result) == 2
        assert result[0]['title'] == 'Apple Reports Strong Q4 Earnings'
        assert result[0]['source'] == 'Reuters'
        assert 'published_at' in result[0]
        assert result[0]['ticker'] == ''  # No ticker for general news
        
        # Verify fetcher was called
        self.mock_news_fetcher.get_news.assert_called_once_with(query=None, limit=50)
        
        # Verify metrics
        assert self.adapter.request_count == 1
    
    def test_get_latest_news_with_query(self):
        """Test latest news with query parameter."""
        result = self.adapter.get_latest_news(query="Apple", limit=10)
        
        assert len(result) == 2
        self.mock_news_fetcher.get_news.assert_called_once_with(query="Apple", limit=10)
    
    def test_get_company_news(self):
        """Test company-specific news fetching."""
        result = self.adapter.get_company_news(ticker="AAPL", limit=5)
        
        assert len(result) == 2
        assert result[0]['ticker'] == 'AAPL'  # Should have ticker set
        assert result[1]['ticker'] == 'AAPL'
        
        self.mock_news_fetcher.get_news.assert_called_once_with(query="AAPL", limit=5)
    
    def test_filter_by_since(self):
        """Test filtering news by since date."""
        # Set since to filter out older news
        since_dt = datetime(2025, 1, 19, 10, 0, 0, tzinfo=timezone.utc)
        
        result = self.adapter.get_latest_news(since=since_dt)
        
        # Should only return news published after 10:00 AM
        assert len(result) == 1  # Only the Apple news at 10:30 AM
        assert result[0]['title'] == 'Apple Reports Strong Q4 Earnings'
    
    def test_normalize_news_items(self):
        """Test news item normalization."""
        normalized = self.adapter._normalize_news_items(self.sample_news_items)
        
        assert len(normalized) == 2
        
        # Check first item
        item = normalized[0]
        assert item['title'] == 'Apple Reports Strong Q4 Earnings'
        assert item['source'] == 'Reuters'
        assert item['summary'] == 'Apple Inc. reported better-than-expected quarterly results.'
        assert item['url'] == 'https://example.com/apple-earnings'
        assert item['category'] == 'earnings'
        assert item['ticker'] == ''
        
        # Check published_at format
        assert item['published_at'] == '2025-01-19T10:30:00+00:00'
    
    def test_normalize_news_items_with_ticker(self):
        """Test news item normalization with ticker."""
        normalized = self.adapter._normalize_news_items(self.sample_news_items, ticker="AAPL")
        
        assert len(normalized) == 2
        assert normalized[0]['ticker'] == 'AAPL'
        assert normalized[1]['ticker'] == 'AAPL'
    
    def test_cache_functionality(self):
        """Test caching functionality."""
        # First call - should fetch from fetcher
        result1 = self.adapter.get_latest_news(query="test")
        assert len(result1) == 2
        assert self.adapter.request_count == 1
        assert self.adapter.cache_hit_count == 0
        
        # Second call - should hit cache
        result2 = self.adapter.get_latest_news(query="test")
        assert len(result2) == 2
        assert self.adapter.request_count == 2
        assert self.adapter.cache_hit_count == 1
        
        # Fetcher should only be called once
        assert self.mock_news_fetcher.get_news.call_count == 1
    
    def test_error_handling(self):
        """Test error handling in news fetching."""
        # Mock fetcher to raise exception
        self.mock_news_fetcher.get_news.side_effect = Exception("API Error")
        
        result = self.adapter.get_latest_news()
        
        # Should return empty list on error
        assert result == []
        assert self.adapter.error_count == 1
    
    def test_error_handling_with_cache_fallback(self):
        """Test error handling with cache fallback."""
        # First call to populate cache
        result1 = self.adapter.get_latest_news(query="test")
        assert len(result1) == 2
        
        # Mock fetcher to raise exception on second call
        self.mock_news_fetcher.get_news.side_effect = Exception("API Error")
        
        # Second call should return cached data
        result2 = self.adapter.get_latest_news(query="test")
        assert len(result2) == 2  # Should return cached data
        assert self.adapter.error_count == 1
    
    def test_metrics(self):
        """Test metrics collection."""
        # Make some requests
        self.adapter.get_latest_news()  # 1 request, 0 cache hits
        self.adapter.get_latest_news()  # 2 requests, 1 cache hit
        self.adapter.get_company_news("AAPL")  # 3 requests, 1 cache hit
        
        metrics = self.adapter.get_metrics()
        
        assert metrics['request_count'] == 3
        assert metrics['cache_hit_count'] == 1
        assert metrics['error_count'] == 0
        assert metrics['cache_hit_rate'] == 1/3
        assert metrics['memory_cache_size'] > 0
    
    def test_invalid_datetime_handling(self):
        """Test handling of invalid datetime formats."""
        # Mock news with invalid datetime
        invalid_news = [{
            'title': 'Test News',
            'summary': 'Test summary',
            'source': 'Test Source',
            'published_at': 'invalid-datetime',
            'url': 'https://example.com',
            'category': 'market'
        }]
        
        self.mock_news_fetcher.get_news.return_value = invalid_news
        
        result = self.adapter.get_latest_news()
        
        # Should handle invalid datetime gracefully
        assert len(result) == 1
        assert result[0]['title'] == 'Test News'
        # Should use current time for invalid datetime
        assert 'published_at' in result[0]
    
    def test_empty_news_items(self):
        """Test handling of empty news items."""
        self.mock_news_fetcher.get_news.return_value = []
        
        result = self.adapter.get_latest_news()
        
        assert result == []
        assert self.adapter.request_count == 1

if __name__ == "__main__":
    pytest.main([__file__])
