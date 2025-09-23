# test_e2e.py - End-to-end tests for all API endpoints
import pytest
import sys
import os
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock
import json
from datetime import datetime, timezone

# Add backend to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.main import app

class TestE2E:
    """End-to-end tests for all API endpoints."""
    
    def setup_method(self):
        """Set up test client."""
        self.client = TestClient(app)
    
    def test_health_endpoints(self):
        """Test health check endpoints."""
        # Test basic health check
        response = self.client.get("/healthz")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "timestamp" in data
        assert data["version"] == "1.0.0"
        
        # Test health data endpoint
        response = self.client.get("/api/health/data")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] in ["ok", "degraded"]
        assert "providers" in data
        assert "cache_status" in data
        assert "database_status" in data
    
    def test_api_root(self):
        """Test API root endpoint."""
        response = self.client.get("/api/")
        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "PortAI API v1"
        assert "endpoints" in data
        assert "health" in data["endpoints"]
        assert "docs" in data["endpoints"]
    
    def test_root_redirect(self):
        """Test root redirect."""
        response = self.client.get("/", follow_redirects=False)
        assert response.status_code == 302
        assert response.headers["location"] == "/api/"
    
    @patch('backend.data.price_adapter.PriceFetcherAdapter.load_single_df')
    def test_fetch_price_endpoint(self, mock_load_df):
        """Test price fetching endpoint."""
        # Mock price data
        mock_df = MagicMock()
        mock_df.empty = False
        mock_df.iloc = MagicMock()
        mock_df.iloc.__getitem__.return_value = {
            'close': 150.0,
            'open': 148.0,
            'volume': 1000000
        }
        mock_df.iloc.__getitem__.return_value.name = datetime.now(timezone.utc)
        mock_load_df.return_value = mock_df
        
        response = self.client.get("/api/fetch/price/AAPL")
        assert response.status_code == 200
        data = response.json()
        assert data["ticker"] == "AAPL"
        assert data["current_price"] == 150.0
        assert data["change"] == 2.0
        assert data["volume"] == 1000000
    
    @patch('backend.data.price_adapter.PriceFetcherAdapter.load_single_df')
    def test_fetch_price_invalid_ticker(self, mock_load_df):
        """Test price fetching with invalid ticker."""
        mock_df = MagicMock()
        mock_df.empty = True
        mock_load_df.return_value = mock_df
        
        response = self.client.get("/api/fetch/price/INVALID")
        assert response.status_code == 404
        data = response.json()
        assert "error" in data
        assert "No data found" in data["error"]["message"]
    
    @patch('backend.data.fetch.NewsAdapter.get_latest_news')
    def test_fetch_news_endpoint(self, mock_get_news):
        """Test news fetching endpoint."""
        # Mock news data
        mock_news = [
            {
                'published_at': '2025-01-19T10:30:00+00:00',
                'source': 'Reuters',
                'title': 'Test News',
                'url': 'https://example.com',
                'summary': 'Test summary',
                'ticker': '',
                'category': 'market'
            }
        ]
        mock_get_news.return_value = mock_news
        
        response = self.client.get("/api/fetch/news")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 1
        assert data[0]["title"] == "Test News"
        assert data[0]["source"] == "Reuters"
    
    @patch('backend.data.fetch.NewsAdapter.get_company_news')
    def test_fetch_company_news_endpoint(self, mock_get_news):
        """Test company news fetching endpoint."""
        # Mock news data
        mock_news = [
            {
                'published_at': '2025-01-19T10:30:00+00:00',
                'source': 'Bloomberg',
                'title': 'Apple Earnings Beat',
                'url': 'https://example.com/apple',
                'summary': 'Apple reported strong earnings',
                'ticker': 'AAPL',
                'category': 'earnings'
            }
        ]
        mock_get_news.return_value = mock_news
        
        response = self.client.get("/api/fetch/news/AAPL")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 1
        assert data[0]["title"] == "Apple Earnings Beat"
        assert data[0]["ticker"] == "AAPL"
    
    def test_fetch_news_invalid_since_parameter(self):
        """Test news fetching with invalid since parameter."""
        response = self.client.get("/api/fetch/news?since=invalid-date")
        assert response.status_code == 400
        data = response.json()
        assert "error" in data
        assert "Invalid 'since' parameter format" in data["error"]["message"]
    
    def test_fetch_news_limit_validation(self):
        """Test news fetching with invalid limit parameter."""
        # Test limit too high
        response = self.client.get("/api/fetch/news?limit=101")
        assert response.status_code == 422
        
        # Test limit too low
        response = self.client.get("/api/fetch/news?limit=0")
        assert response.status_code == 422
    
    @patch('backend.services.recommender_service.RecommenderService.shortlist')
    def test_shortlist_endpoint(self, mock_shortlist):
        """Test shortlist recommendation endpoint."""
        # Mock shortlist data
        mock_shortlist.return_value = {
            "as_of": "2025-01-19",
            "shortlist": [
                {"ticker": "AAPL", "score": 0.8},
                {"ticker": "MSFT", "score": 0.7}
            ]
        }
        
        response = self.client.get("/api/recommend/shortlist?limit=2")
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        # Note: This will fail if the shortlist endpoint tries to get individual recommendations
    
    @patch('backend.services.recommender_service.RecommenderService.stock_recommend')
    def test_stock_recommendation_endpoint(self, mock_recommend):
        """Test stock recommendation endpoint."""
        # Mock recommendation
        mock_plan = MagicMock()
        mock_plan.ticker = "AAPL"
        mock_plan.action = "BUY"
        mock_plan.meta_proba = 0.75
        mock_plan.reason = "MM"
        mock_plan.entry = 150.0
        mock_plan.tp = 160.0
        mock_plan.sl = 140.0
        mock_plan.features = {"rsi": 45.0}
        mock_recommend.return_value = mock_plan
        
        response = self.client.post(
            "/api/recommend/stock/AAPL",
            json={"user_context": {"user_id": "test_user"}}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["ticker"] == "AAPL"
        assert data["action"] == "BUY"
        assert data["probability"] == 0.75
    
    @patch('backend.services.recommender_service.RecommenderService.portfolio_recommend')
    @patch('backend.services.user_service.UserService.load_user_context')
    def test_portfolio_recommendation_endpoint(self, mock_load_context, mock_recommend):
        """Test portfolio recommendation endpoint."""
        # Mock user context
        mock_user = MagicMock()
        mock_user.equity = 100000.0
        mock_user.holdings = {}
        mock_user.watchlist = ["AAPL", "MSFT"]
        mock_load_context.return_value = mock_user
        
        # Mock portfolio recommendation
        mock_recommend.return_value = {
            "buys": [],
            "sells": [],
            "adds": []
        }
        
        response = self.client.post(
            "/api/recommend/portfolio",
            json={
                "user_id": "test_user",
                "equity": 100000.0,
                "holdings": {},
                "watchlist": ["AAPL", "MSFT"]
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert "proposed_trades" in data
    
    def test_portfolio_recommendation_user_not_found(self):
        """Test portfolio recommendation with non-existent user."""
        with patch('backend.services.user_service.UserService.load_user_context', return_value=None):
            response = self.client.post(
                "/api/recommend/portfolio",
                json={
                    "user_id": "nonexistent_user",
                    "equity": 100000.0,
                    "holdings": {},
                    "watchlist": ["AAPL"]
                }
            )
            assert response.status_code == 404
            data = response.json()
            assert "error" in data
            assert "User not found" in data["error"]["message"]
    
    @patch('backend.services.user_service.UserService.create_user')
    def test_user_creation_endpoint(self, mock_create_user):
        """Test user creation endpoint."""
        # Mock user creation
        mock_user_context = MagicMock()
        mock_user_context.user_id = "test_user"
        mock_user_context.equity = 50000.0
        mock_create_user.return_value = mock_user_context
        
        # Mock repository response
        with patch('backend.services.user_service.UserService.users_repo') as mock_repo:
            mock_repo.get_user.return_value = {
                'user_id': 'test_user',
                'email': 'test@example.com',
                'name': 'Test User',
                'equity': 50000.0,
                'risk_tolerance': 'MODERATE',
                'created_at': datetime.now(timezone.utc),
                'updated_at': datetime.now(timezone.utc)
            }
            
            response = self.client.post(
                "/api/users/",
                json={
                    "user_id": "test_user",
                    "email": "test@example.com",
                    "name": "Test User",
                    "equity": 50000.0,
                    "risk_tolerance": "MODERATE"
                }
            )
            assert response.status_code == 200
            data = response.json()
            assert data["user_id"] == "test_user"
            assert data["email"] == "test@example.com"
            assert data["equity"] == 50000.0
    
    def test_user_creation_validation_error(self):
        """Test user creation with validation error."""
        response = self.client.post(
            "/api/users/",
            json={
                "user_id": "",  # Invalid empty user_id
                "email": "invalid-email",  # Invalid email format
                "equity": -1000  # Invalid negative equity
            }
        )
        assert response.status_code == 422
        data = response.json()
        assert "error" in data
        assert "validation_errors" in data["error"]["details"]
    
    @patch('backend.services.user_service.UserService.users_repo')
    def test_user_get_endpoint(self, mock_repo):
        """Test user retrieval endpoint."""
        # Mock user data
        mock_repo.get_user.return_value = {
            'user_id': 'test_user',
            'email': 'test@example.com',
            'name': 'Test User',
            'equity': 50000.0,
            'risk_tolerance': 'MODERATE',
            'created_at': datetime.now(timezone.utc),
            'updated_at': datetime.now(timezone.utc)
        }
        
        response = self.client.get("/api/users/test_user")
        assert response.status_code == 200
        data = response.json()
        assert data["user_id"] == "test_user"
        assert data["email"] == "test@example.com"
    
    def test_user_get_not_found(self):
        """Test user retrieval with non-existent user."""
        with patch('backend.services.user_service.UserService.users_repo') as mock_repo:
            mock_repo.get_user.return_value = None
            
            response = self.client.get("/api/users/nonexistent_user")
            assert response.status_code == 404
            data = response.json()
            assert "error" in data
            assert "User not found" in data["error"]["message"]
    
    @patch('backend.services.user_service.UserService.load_user_context')
    def test_user_context_endpoint(self, mock_load_context):
        """Test user context retrieval endpoint."""
        # Mock user context
        mock_context = MagicMock()
        mock_context.user_id = "test_user"
        mock_context.equity = 100000.0
        mock_context.holdings = {}
        mock_context.watchlist = ["AAPL"]
        mock_context.risk_per_trade_bps = 100
        mock_context.max_positions = 10
        mock_load_context.return_value = mock_context
        
        response = self.client.get("/api/users/test_user/context")
        assert response.status_code == 200
        data = response.json()
        assert data["user_id"] == "test_user"
        assert data["equity"] == 100000.0
        assert data["holdings"] == []
        assert data["watchlist"] == ["AAPL"]
    
    @patch('backend.services.trading_service.TradingService.place_order')
    def test_order_placement_endpoint(self, mock_place_order):
        """Test order placement endpoint."""
        # Mock order creation
        mock_order = {
            'id': 1,
            'user_id': 'test_user',
            'ticker': 'AAPL',
            'transaction_type': 'BUY',
            'shares': 10.0,
            'price_per_share': 150.0,
            'total_amount': 1501.0,
            'fees': 1.0,
            'transaction_date': datetime.now(timezone.utc),
            'notes': 'Order placed',
            'created_at': datetime.now(timezone.utc)
        }
        mock_place_order.return_value = mock_order
        
        response = self.client.post(
            "/api/users/test_user/orders",
            json={
                "ticker": "AAPL",
                "side": "BUY",
                "quantity": 10,
                "price": 150.0,
                "fees": 1.0
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert data["ticker"] == "AAPL"
        assert data["transaction_type"] == "BUY"
        assert data["shares"] == 10.0
    
    def test_order_placement_validation_error(self):
        """Test order placement with validation error."""
        response = self.client.post(
            "/api/users/test_user/orders",
            json={
                "ticker": "",  # Invalid empty ticker
                "side": "INVALID",  # Invalid side
                "quantity": -5,  # Invalid negative quantity
                "price": -100.0  # Invalid negative price
            }
        )
        assert response.status_code == 422
        data = response.json()
        assert "error" in data
        assert "validation_errors" in data["error"]["details"]
    
    @patch('backend.services.trading_service.TradingService.get_order_history')
    def test_order_history_endpoint(self, mock_get_history):
        """Test order history endpoint."""
        # Mock order history
        mock_orders = [
            {
                'id': 1,
                'user_id': 'test_user',
                'ticker': 'AAPL',
                'transaction_type': 'BUY',
                'shares': 10.0,
                'price_per_share': 150.0,
                'total_amount': 1501.0,
                'fees': 1.0,
                'transaction_date': datetime.now(timezone.utc),
                'notes': 'Buy order',
                'created_at': datetime.now(timezone.utc)
            }
        ]
        mock_get_history.return_value = mock_orders
        
        response = self.client.get("/api/users/test_user/orders")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 1
        assert data[0]["ticker"] == "AAPL"
        assert data[0]["transaction_type"] == "BUY"
    
    def test_cors_headers(self):
        """Test CORS headers are present."""
        response = self.client.options("/api/")
        assert response.status_code == 200
        assert "access-control-allow-origin" in response.headers
    
    def test_request_id_header(self):
        """Test that request ID is added to response headers."""
        response = self.client.get("/api/")
        assert response.status_code == 200
        assert "x-request-id" in response.headers
        assert response.headers["x-request-id"] is not None
    
    def test_openapi_docs_endpoint(self):
        """Test OpenAPI documentation endpoint."""
        response = self.client.get("/api/docs")
        assert response.status_code == 200
    
    def test_openapi_schema_endpoint(self):
        """Test OpenAPI schema endpoint."""
        response = self.client.get("/api/openapi.json")
        assert response.status_code == 200
        data = response.json()
        assert "openapi" in data
        assert "info" in data
        assert "paths" in data

if __name__ == "__main__":
    pytest.main([__file__])
