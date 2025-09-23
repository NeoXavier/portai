# test_news_routes.py - Unit tests for news API routes
import pytest
import sys
import os
from unittest.mock import Mock, patch
from datetime import datetime, timezone
from fastapi.testclient import TestClient

# Add backend to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.api.fetch import router, get_news_adapter
from data.fetch import NewsAdapter

class TestNewsRoutes:
    """Test cases for news API routes."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.mock_adapter = Mock(spec=NewsAdapter)
        
        # Sample news data
        self.sample_news = [
            {
                'published_at': '2025-01-19T10:30:00+00:00',
                'source': 'Reuters',
                'title': 'Apple Reports Strong Q4 Earnings',
                'url': 'https://example.com/apple-earnings',
                'summary': 'Apple Inc. reported better-than-expected quarterly results.',
                'ticker': '',
                'category': 'earnings'
            },
            {
                'published_at': '2025-01-19T09:15:00+00:00',
                'source': 'Bloomberg',
                'title': 'Federal Reserve Hints at Rate Cut',
                'url': 'https://example.com/fed-news',
                'summary': 'Fed officials suggest potential monetary policy adjustments.',
                'ticker': '',
                'category': 'economy'
            }
        ]
        
        self.mock_adapter.get_latest_news.return_value = self.sample_news
        self.mock_adapter.get_company_news.return_value = self.sample_news
    
    def test_get_financial_news_success(self):
        """Test successful financial news endpoint."""
        # Override dependency
        def override_get_news_adapter():
            return self.mock_adapter
        
        from fastapi import FastAPI
        app = FastAPI()
        app.dependency_overrides[get_news_adapter] = override_get_news_adapter
        app.include_router(router)
        
        client = TestClient(app)
        response = client.get("/api/fetch/news")
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2
        assert data[0]['title'] == 'Apple Reports Strong Q4 Earnings'
        assert data[0]['source'] == 'Reuters'
        
        # Verify adapter was called
        self.mock_adapter.get_latest_news.assert_called_once_with(
            query=None, limit=10, since=None
        )
    
    def test_get_financial_news_with_params(self):
        """Test financial news endpoint with parameters."""
        def override_get_news_adapter():
            return self.mock_adapter
        
        from fastapi import FastAPI
        app = FastAPI()
        app.dependency_overrides[get_news_adapter] = override_get_news_adapter
        app.include_router(router)
        
        client = TestClient(app)
        response = client.get("/api/fetch/news?query=Apple&limit=5&since=2025-01-19T10:00:00Z")
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2
        
        # Verify adapter was called with correct parameters
        expected_since = datetime(2025, 1, 19, 10, 0, 0, tzinfo=timezone.utc)
        self.mock_adapter.get_latest_news.assert_called_once_with(
            query="Apple", limit=5, since=expected_since
        )
    
    def test_get_financial_news_invalid_since(self):
        """Test financial news endpoint with invalid since parameter."""
        def override_get_news_adapter():
            return self.mock_adapter
        
        from fastapi import FastAPI
        app = FastAPI()
        app.dependency_overrides[get_news_adapter] = override_get_news_adapter
        app.include_router(router)
        
        client = TestClient(app)
        response = client.get("/api/fetch/news?since=invalid-datetime")
        
        assert response.status_code == 400
        data = response.json()
        assert "Invalid 'since' parameter format" in data['detail']
    
    def test_get_financial_news_provider_error(self):
        """Test financial news endpoint with provider error."""
        self.mock_adapter.get_latest_news.side_effect = Exception("Provider error")
        
        def override_get_news_adapter():
            return self.mock_adapter
        
        from fastapi import FastAPI
        app = FastAPI()
        app.dependency_overrides[get_news_adapter] = override_get_news_adapter
        app.include_router(router)
        
        client = TestClient(app)
        response = client.get("/api/fetch/news")
        
        assert response.status_code == 502
        data = response.json()
        assert "News provider error" in data['detail']
    
    def test_get_financial_news_rate_limit(self):
        """Test financial news endpoint with rate limit error."""
        self.mock_adapter.get_latest_news.side_effect = Exception("rate limit exceeded")
        
        def override_get_news_adapter():
            return self.mock_adapter
        
        from fastapi import FastAPI
        app = FastAPI()
        app.dependency_overrides[get_news_adapter] = override_get_news_adapter
        app.include_router(router)
        
        client = TestClient(app)
        response = client.get("/api/fetch/news")
        
        assert response.status_code == 429
        data = response.json()
        assert "Rate limit exceeded" in data['detail']
    
    def test_get_company_news_success(self):
        """Test successful company news endpoint."""
        def override_get_news_adapter():
            return self.mock_adapter
        
        from fastapi import FastAPI
        app = FastAPI()
        app.dependency_overrides[get_news_adapter] = override_get_news_adapter
        app.include_router(router)
        
        client = TestClient(app)
        response = client.get("/api/fetch/news/AAPL")
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2
        assert data[0]['title'] == 'Apple Reports Strong Q4 Earnings'
        
        # Verify adapter was called
        self.mock_adapter.get_company_news.assert_called_once_with(
            ticker="AAPL", limit=10, since=None
        )
    
    def test_get_company_news_with_params(self):
        """Test company news endpoint with parameters."""
        def override_get_news_adapter():
            return self.mock_adapter
        
        from fastapi import FastAPI
        app = FastAPI()
        app.dependency_overrides[get_news_adapter] = override_get_news_adapter
        app.include_router(router)
        
        client = TestClient(app)
        response = client.get("/api/fetch/news/AAPL?limit=5&since=2025-01-19T10:00:00Z")
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2
        
        # Verify adapter was called with correct parameters
        expected_since = datetime(2025, 1, 19, 10, 0, 0, tzinfo=timezone.utc)
        self.mock_adapter.get_company_news.assert_called_once_with(
            ticker="AAPL", limit=5, since=expected_since
        )
    
    def test_get_company_news_invalid_since(self):
        """Test company news endpoint with invalid since parameter."""
        def override_get_news_adapter():
            return self.mock_adapter
        
        from fastapi import FastAPI
        app = FastAPI()
        app.dependency_overrides[get_news_adapter] = override_get_news_adapter
        app.include_router(router)
        
        client = TestClient(app)
        response = client.get("/api/fetch/news/AAPL?since=invalid-datetime")
        
        assert response.status_code == 400
        data = response.json()
        assert "Invalid 'since' parameter format" in data['detail']
    
    def test_get_company_news_provider_error(self):
        """Test company news endpoint with provider error."""
        self.mock_adapter.get_company_news.side_effect = Exception("Provider error")
        
        def override_get_news_adapter():
            return self.mock_adapter
        
        from fastapi import FastAPI
        app = FastAPI()
        app.dependency_overrides[get_news_adapter] = override_get_news_adapter
        app.include_router(router)
        
        client = TestClient(app)
        response = client.get("/api/fetch/news/AAPL")
        
        assert response.status_code == 502
        data = response.json()
        assert "News provider error" in data['detail']
    
    def test_validation_errors(self):
        """Test parameter validation."""
        def override_get_news_adapter():
            return self.mock_adapter
        
        from fastapi import FastAPI
        app = FastAPI()
        app.dependency_overrides[get_news_adapter] = override_get_news_adapter
        app.include_router(router)
        
        client = TestClient(app)
        
        # Test limit too high
        response = client.get("/api/fetch/news?limit=101")
        assert response.status_code == 422  # Validation error
        
        # Test limit too low
        response = client.get("/api/fetch/news?limit=0")
        assert response.status_code == 422  # Validation error

if __name__ == "__main__":
    pytest.main([__file__])
