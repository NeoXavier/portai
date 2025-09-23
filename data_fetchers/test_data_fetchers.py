"""
Unit tests for data fetchers
Tests data normalization, gap handling, and caching functionality.
"""

import unittest
from unittest.mock import Mock, patch, MagicMock
import pandas as pd
import numpy as np
from datetime import datetime, timezone, timedelta
import tempfile
import os
import sqlite3
from pathlib import Path

# Add parent directory to path for imports
import sys
sys.path.append(str(Path(__file__).parent.parent))

from data_fetchers.price_fetcher import PriceFetcher
from data_fetchers.news_fetcher import NewsFetcher

class TestPriceFetcher(unittest.TestCase):
    """Test cases for PriceFetcher class."""
    
    def setUp(self):
        """Set up test fixtures."""
        # Create temporary database for testing
        self.temp_db = tempfile.NamedTemporaryFile(delete=False, suffix='.db')
        self.temp_db.close()
        
        # Initialize price fetcher with temp database
        self.price_fetcher = PriceFetcher(db_path=self.temp_db.name)
        
        # Create test database schema
        self._create_test_schema()
        
        # Sample test data
        self.sample_data = pd.DataFrame({
            'Open': [100.0, 101.0, 102.0],
            'High': [105.0, 106.0, 107.0],
            'Low': [99.0, 100.0, 101.0],
            'Close': [103.0, 104.0, 105.0],
            'Volume': [1000000, 1100000, 1200000]
        }, index=pd.date_range('2024-01-01', periods=3, freq='B'))
        
        # Add Adj Close column
        self.sample_data['Adj Close'] = self.sample_data['Close']
    
    def tearDown(self):
        """Clean up test fixtures."""
        # Remove temporary database
        if os.path.exists(self.temp_db.name):
            os.unlink(self.temp_db.name)
    
    def _create_test_schema(self):
        """Create test database schema."""
        conn = sqlite3.connect(self.temp_db.name)
        cursor = conn.cursor()
        
        # Create market_cache table
        cursor.execute("""
            CREATE TABLE market_cache (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker TEXT NOT NULL UNIQUE,
                current_price DECIMAL(10,4) NOT NULL,
                change_amount DECIMAL(10,4) NOT NULL,
                change_percent DECIMAL(5,2) NOT NULL,
                volume BIGINT NOT NULL,
                market_cap BIGINT,
                high_52_week DECIMAL(10,4),
                low_52_week DECIMAL(10,4),
                pe_ratio DECIMAL(8,2),
                dividend_yield DECIMAL(5,2),
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create historical_prices table
        cursor.execute("""
            CREATE TABLE historical_prices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker TEXT NOT NULL,
                date DATE NOT NULL,
                open_price DECIMAL(10,4) NOT NULL,
                high_price DECIMAL(10,4) NOT NULL,
                low_price DECIMAL(10,4) NOT NULL,
                close_price DECIMAL(10,4) NOT NULL,
                adjusted_close DECIMAL(10,4) NOT NULL,
                volume BIGINT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(ticker, date)
            )
        """)
        
        conn.commit()
        conn.close()
    
    def test_normalize_timestamp(self):
        """Test timestamp normalization to UTC."""
        # Test with timezone-aware timestamp
        tz_aware = datetime(2024, 1, 1, 12, 0, tzinfo=timezone(timedelta(hours=-5)))
        normalized = self.price_fetcher._normalize_timestamp(tz_aware)
        self.assertEqual(normalized.tzinfo, timezone.utc)
        self.assertEqual(normalized.hour, 17)  # -5 to UTC = +5 hours
        
        # Test with naive timestamp
        naive = datetime(2024, 1, 1, 12, 0)
        normalized = self.price_fetcher._normalize_timestamp(naive)
        self.assertEqual(normalized.tzinfo, timezone.utc)
        
        # Test with string timestamp
        string_ts = "2024-01-01T12:00:00"
        normalized = self.price_fetcher._normalize_timestamp(string_ts)
        self.assertEqual(normalized.tzinfo, timezone.utc)
    
    def test_fill_gaps(self):
        """Test gap filling in price data."""
        # Create data with gaps (missing business days)
        start_date = datetime(2024, 1, 1, tzinfo=timezone.utc)
        end_date = datetime(2024, 1, 10, tzinfo=timezone.utc)
        
        # Data with gaps
        data_with_gaps = pd.DataFrame({
            'Open': [100.0, 101.0, 103.0],  # Missing some days
            'High': [105.0, 106.0, 107.0],
            'Low': [99.0, 100.0, 101.0],
            'Close': [103.0, 104.0, 105.0],
            'Volume': [1000000, 1100000, 1200000]
        }, index=pd.to_datetime(['2024-01-01', '2024-01-03', '2024-01-05']))
        
        filled_data = self.price_fetcher._fill_gaps(data_with_gaps, start_date, end_date)
        
        # Should have more rows (business days)
        self.assertGreater(len(filled_data), len(data_with_gaps))
        
        # No NaN values should remain
        self.assertFalse(filled_data.isna().any().any())
    
    def test_cache_market_data(self):
        """Test caching market data to database."""
        price_data = {
            'ticker': 'TEST',
            'current_price': 100.0,
            'change_amount': 2.0,
            'change_percent': 2.0,
            'volume': 1000000,
            'market_cap': 1000000000,
            'high_52_week': 110.0,
            'low_52_week': 90.0,
            'pe_ratio': 20.0,
            'dividend_yield': 2.0,
            'last_updated': datetime.now(timezone.utc)
        }
        
        # Cache the data
        self.price_fetcher._cache_market_data(price_data)
        
        # Verify it was cached
        cached_data = self.price_fetcher.get_cached_price('TEST')
        self.assertIsNotNone(cached_data)
        self.assertEqual(cached_data['ticker'], 'TEST')
        self.assertEqual(cached_data['current_price'], 100.0)
    
    def test_get_cached_price(self):
        """Test retrieving cached price data."""
        # Insert test data directly
        conn = sqlite3.connect(self.temp_db.name)
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO market_cache 
            (ticker, current_price, change_amount, change_percent, volume, last_updated)
            VALUES (?, ?, ?, ?, ?, ?)
        """, ('TEST', 100.0, 2.0, 2.0, 1000000, datetime.now(timezone.utc)))
        
        conn.commit()
        conn.close()
        
        # Retrieve cached data
        cached_data = self.price_fetcher.get_cached_price('TEST')
        self.assertIsNotNone(cached_data)
        self.assertEqual(cached_data['ticker'], 'TEST')
    
    def test_get_cached_price_expired(self):
        """Test that expired cache data is not returned."""
        # Insert expired data
        conn = sqlite3.connect(self.temp_db.name)
        cursor = conn.cursor()
        
        expired_time = datetime.now(timezone.utc) - timedelta(hours=2)
        cursor.execute("""
            INSERT INTO market_cache 
            (ticker, current_price, change_amount, change_percent, volume, last_updated)
            VALUES (?, ?, ?, ?, ?, ?)
        """, ('TEST', 100.0, 2.0, 2.0, 1000000, expired_time))
        
        conn.commit()
        conn.close()
        
        # Should not return expired data
        cached_data = self.price_fetcher.get_cached_price('TEST')
        self.assertIsNone(cached_data)

class TestNewsFetcher(unittest.TestCase):
    """Test cases for NewsFetcher class."""
    
    def setUp(self):
        """Set up test fixtures."""
        # Create temporary database for testing
        self.temp_db = tempfile.NamedTemporaryFile(delete=False, suffix='.db')
        self.temp_db.close()
        
        # Initialize news fetcher with temp database
        self.news_fetcher = NewsFetcher(db_path=self.temp_db.name)
        
        # Create test database schema
        self._create_test_schema()
        
        # Sample test news
        self.sample_news = [
            {
                'title': 'Test News Article',
                'summary': 'This is a test news summary',
                'source': 'Test Source',
                'published_at': datetime.now(timezone.utc).isoformat(),
                'url': 'https://example.com/test',
                'category': 'market'
            }
        ]
    
    def tearDown(self):
        """Clean up test fixtures."""
        # Remove temporary database
        if os.path.exists(self.temp_db.name):
            os.unlink(self.temp_db.name)
    
    def _create_test_schema(self):
        """Create test database schema."""
        conn = sqlite3.connect(self.temp_db.name)
        cursor = conn.cursor()
        
        # Create news_cache table
        cursor.execute("""
            CREATE TABLE news_cache (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                news_id TEXT NOT NULL UNIQUE,
                title TEXT NOT NULL,
                summary TEXT,
                source TEXT NOT NULL,
                published_at TIMESTAMP NOT NULL,
                category TEXT,
                url TEXT,
                content_hash TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        conn.commit()
        conn.close()
    
    def test_generate_content_hash(self):
        """Test content hash generation for deduplication."""
        title = "Test Title"
        summary = "Test Summary"
        source = "Test Source"
        
        hash1 = self.news_fetcher._generate_content_hash(title, summary, source)
        hash2 = self.news_fetcher._generate_content_hash(title, summary, source)
        
        # Same content should generate same hash
        self.assertEqual(hash1, hash2)
        
        # Different content should generate different hash
        hash3 = self.news_fetcher._generate_content_hash(title, summary, "Different Source")
        self.assertNotEqual(hash1, hash3)
    
    def test_categorize_news(self):
        """Test news categorization logic."""
        # Test crypto category
        crypto_title = "Bitcoin Surges to New Highs"
        crypto_summary = "Cryptocurrency market shows strong momentum"
        category = self.news_fetcher._categorize_news(crypto_title, crypto_summary)
        self.assertEqual(category, 'crypto')
        
        # Test earnings category
        earnings_title = "Apple Reports Strong Q4 Earnings"
        earnings_summary = "Company beats revenue expectations"
        category = self.news_fetcher._categorize_news(earnings_title, earnings_summary)
        self.assertEqual(category, 'earnings')
        
        # Test economy category
        economy_title = "Federal Reserve Announces Rate Decision"
        economy_summary = "Interest rates remain unchanged"
        category = self.news_fetcher._categorize_news(economy_title, economy_summary)
        self.assertEqual(category, 'economy')
        
        # Test default market category
        market_title = "Stock Market Shows Mixed Results"
        market_summary = "Trading volume increases"
        category = self.news_fetcher._categorize_news(market_title, market_summary)
        self.assertEqual(category, 'market')
    
    def test_normalize_news_data(self):
        """Test news data normalization."""
        normalized_items = self.news_fetcher._normalize_news_data(self.sample_news)
        
        self.assertEqual(len(normalized_items), 1)
        item = normalized_items[0]
        
        # Check required fields
        self.assertIn('id', item)
        self.assertIn('title', item)
        self.assertIn('summary', item)
        self.assertIn('source', item)
        self.assertIn('published_at', item)
        self.assertIn('category', item)
        self.assertIn('content_hash', item)
        
        # Check data types
        self.assertIsInstance(item['published_at'], datetime)
        self.assertEqual(item['published_at'].tzinfo, timezone.utc)
    
    def test_cache_news_data(self):
        """Test caching news data to database."""
        # Normalize sample news
        normalized_items = self.news_fetcher._normalize_news_data(self.sample_news)
        
        # Cache the data
        self.news_fetcher._cache_news_data(normalized_items)
        
        # Verify it was cached
        cached_news = self.news_fetcher.get_cached_news(limit=10)
        self.assertEqual(len(cached_news), 1)
        self.assertEqual(cached_news[0]['title'], 'Test News Article')
    
    def test_get_cached_news(self):
        """Test retrieving cached news data."""
        # Insert test data directly
        conn = sqlite3.connect(self.temp_db.name)
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO news_cache 
            (news_id, title, summary, source, published_at, category, url, content_hash)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            'test123',
            'Test News',
            'Test Summary',
            'Test Source',
            datetime.now(timezone.utc),
            'market',
            'https://example.com',
            'testhash123'
        ))
        
        conn.commit()
        conn.close()
        
        # Retrieve cached news
        cached_news = self.news_fetcher.get_cached_news(limit=10)
        self.assertEqual(len(cached_news), 1)
        self.assertEqual(cached_news[0]['title'], 'Test News')
    
    def test_get_mock_news(self):
        """Test mock news data generation."""
        # Test without query
        mock_news = self.news_fetcher._get_mock_news(limit=3)
        self.assertEqual(len(mock_news), 3)
        
        # Test with query
        mock_news = self.news_fetcher._get_mock_news(query='federal reserve', limit=5)
        self.assertGreater(len(mock_news), 0)
        
        # Check that all items contain the query
        for item in mock_news:
            content = f"{item['title']} {item['summary']}".lower()
            self.assertIn('federal reserve', content)
    
    @patch('data_fetchers.news_fetcher.requests.get')
    def test_fetch_from_news_api(self, mock_get):
        """Test NewsAPI integration with mocked response."""
        # Mock successful response
        mock_response = Mock()
        mock_response.json.return_value = {
            'articles': [
                {
                    'title': 'Test Article',
                    'description': 'Test Description',
                    'source': {'name': 'Test Source'},
                    'publishedAt': '2024-01-01T12:00:00Z',
                    'url': 'https://example.com'
                }
            ]
        }
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response
        
        # Set API key
        self.news_fetcher.news_api_key = 'test_key'
        
        # Test API call
        news_items = self.news_fetcher._fetch_from_news_api('test query', limit=1)
        self.assertEqual(len(news_items), 1)
        self.assertEqual(news_items[0]['title'], 'Test Article')
    
    def test_news_summary(self):
        """Test news summary generation."""
        # Insert test news data
        conn = sqlite3.connect(self.temp_db.name)
        cursor = conn.cursor()
        
        # Insert news from different categories
        categories = ['market', 'crypto', 'earnings', 'economy']
        for i, category in enumerate(categories):
            cursor.execute("""
                INSERT INTO news_cache 
                (news_id, title, summary, source, published_at, category, url, content_hash)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                f'test{i}',
                f'Test {category}',
                f'Summary {category}',
                'Test Source',
                datetime.now(timezone.utc),
                category,
                'https://example.com',
                f'hash{i}'
            ))
        
        conn.commit()
        conn.close()
        
        # Get summary
        summary = self.news_fetcher.get_news_summary(days=7)
        
        self.assertEqual(summary['total_articles'], 4)
        self.assertEqual(len(summary['category_breakdown']), 4)
        self.assertIn('market', summary['category_breakdown'])

class TestDataFetchersIntegration(unittest.TestCase):
    """Integration tests for data fetchers."""
    
    def setUp(self):
        """Set up test fixtures."""
        # Create temporary database for testing
        self.temp_db = tempfile.NamedTemporaryFile(delete=False, suffix='.db')
        self.temp_db.close()
        
        # Initialize both fetchers
        self.price_fetcher = PriceFetcher(db_path=self.temp_db.name)
        self.news_fetcher = NewsFetcher(db_path=self.temp_db.name)
        
        # Create test database schema
        self._create_test_schema()
    
    def tearDown(self):
        """Clean up test fixtures."""
        if os.path.exists(self.temp_db.name):
            os.unlink(self.temp_db.name)
    
    def _create_test_schema(self):
        """Create test database schema."""
        conn = sqlite3.connect(self.temp_db.name)
        cursor = conn.cursor()
        
        # Create all required tables
        cursor.executescript("""
            CREATE TABLE market_cache (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker TEXT NOT NULL UNIQUE,
                current_price DECIMAL(10,4) NOT NULL,
                change_amount DECIMAL(10,4) NOT NULL,
                change_percent DECIMAL(5,2) NOT NULL,
                volume BIGINT NOT NULL,
                market_cap BIGINT,
                high_52_week DECIMAL(10,4),
                low_52_week DECIMAL(10,4),
                pe_ratio DECIMAL(8,2),
                dividend_yield DECIMAL(5,2),
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            
            CREATE TABLE news_cache (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                news_id TEXT NOT NULL UNIQUE,
                title TEXT NOT NULL,
                summary TEXT,
                source TEXT NOT NULL,
                published_at TIMESTAMP NOT NULL,
                category TEXT,
                url TEXT,
                content_hash TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        
        conn.commit()
        conn.close()
    
    def test_combined_data_fetching(self):
        """Test that both fetchers can work together."""
        # Fetch some news
        news_items = self.news_fetcher.get_news(query='market', limit=3)
        self.assertGreater(len(news_items), 0)
        
        # Verify news was cached
        cached_news = self.news_fetcher.get_cached_news(limit=10)
        self.assertGreater(len(cached_news), 0)
        
        # Test that database is accessible from both fetchers
        self.assertTrue(os.path.exists(self.temp_db.name))
        
        # Check database size
        db_size = os.path.getsize(self.temp_db.name)
        self.assertGreater(db_size, 0)

if __name__ == '__main__':
    # Run tests
    unittest.main(verbosity=2)
