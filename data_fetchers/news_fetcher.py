"""
Financial News Fetcher
Fetches financial news from various sources and caches to database.
"""

import requests
import json
import hashlib
from datetime import datetime, timezone, timedelta
from typing import Optional, Dict, List
import sqlite3
import logging
import os
from dotenv import load_dotenv
from pathlib import Path

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class NewsFetcher:
    """Fetches financial news from various sources and caches to database."""

    def __init__(self, db_path: Optional[str] = None):
        """Initialize news fetcher with database connection."""
        if db_path is None:
            # Default to ../db/portai.db relative to this file
            current_dir = Path(__file__).parent
            self.db_path = str(current_dir.parent / "db" / "portai.db")
        else:
            self.db_path = db_path
        self.cache_ttl_hours = 24  # News cache TTL in hours

        # API configuration
        self.news_api_key = os.getenv("NEWS_API_KEY")
        self.alpha_vantage_key = os.getenv("ALPHA_VANTAGE_KEY")

        # Fallback to mock data if no API keys
        self.use_mock_data = not (self.news_api_key or self.alpha_vantage_key)
        if self.use_mock_data:
            logger.warning("No API keys found, using mock data")

    def _get_db_connection(self) -> sqlite3.Connection:
        """Get database connection."""
        try:
            # print out full path of db_path for debugging
            full_db_path = Path(self.db_path).resolve()
            logger.info(f"Connecting to database at: {full_db_path}")
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            return conn
        except sqlite3.Error as e:
            logger.error(f"Database connection error: {e}")
            raise

    def _generate_content_hash(self, title: str, summary: str, source: str) -> str:
        """Generate hash for content deduplication."""
        content = f"{title}{summary}{source}".lower().strip()
        return hashlib.md5(content.encode()).hexdigest()

    def _fetch_from_news_api(self, query: str, limit: int = 10) -> List[Dict]:
        """Fetch news from NewsAPI.org."""
        if not self.news_api_key:
            return []

        try:
            url = "https://newsapi.org/v2/everything"
            params = {
                'q': query,
                'apiKey': self.news_api_key,
                'language': 'en',
                'sortBy': 'publishedAt',
                'pageSize': min(limit, 100),  # API limit
                'domains': 'bloomberg.com,reuters.com,cnbc.com,wsj.com,ft.com'
            }

            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()

            data = response.json()
            articles = data.get('articles', [])

            news_items = []
            for article in articles:
                if article.get('title') and article.get('description'):
                    news_items.append({
                        'title': article['title'],
                        'summary': article['description'],
                        'source': article['source']['name'],
                        'published_at': article['publishedAt'],
                        'url': article['url'],
                        'category': self._categorize_news(article['title'], article['description'])
                    })

            logger.info(f"Fetched {len(news_items)} articles from NewsAPI")
            return news_items

        except requests.RequestException as e:
            logger.error(f"NewsAPI request error: {e}")
            return []
        except Exception as e:
            logger.error(f"NewsAPI error: {e}")
            return []

    def _fetch_from_alpha_vantage(self, query: str, limit: int = 10) -> List[Dict]:
        """Fetch news from Alpha Vantage News API."""
        if not self.alpha_vantage_key:
            return []

        try:
            url = "https://www.alphavantage.co/query"
            params = {
                'function': 'NEWS_SENTIMENT',
                'tickers': query,
                'apikey': self.alpha_vantage_key,
                'limit': min(limit, 200)  # API limit
            }

            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()

            data = response.json()
            articles = data.get('feed', [])

            news_items = []
            for article in articles:
                if article.get('title') and article.get('summary'):
                    news_items.append({
                        'title': article['title'],
                        'summary': article['summary'],
                        'source': article['source'],
                        'published_at': article['time_published'],
                        'url': article['url'],
                        'category': self._categorize_news(article['title'], article['summary'])
                    })

            logger.info(f"Fetched {len(news_items)} articles from Alpha Vantage")
            return news_items

        except requests.RequestException as e:
            logger.error(f"Alpha Vantage request error: {e}")
            return []
        except Exception as e:
            logger.error(f"Alpha Vantage error: {e}")
            return []

    def _get_mock_news(self, query: str = None, limit: int = 10) -> List[Dict]:
        """Get mock news data for testing and development."""
        mock_news = [
            {
                'title': 'Federal Reserve Signals Potential Rate Cut in Q2 2024',
                'summary': 'Fed officials hint at monetary policy adjustments amid cooling inflation data and economic uncertainty.',
                'source': 'Financial Times',
                'published_at': datetime.now(timezone.utc).isoformat(),
                'url': 'https://example.com/news/article1',
                'category': 'economy'
            },
            {
                'title': 'Tech Stocks Rally as AI Investment Continues',
                'summary': 'Major technology companies see significant gains following strong AI infrastructure spending announcements.',
                'source': 'Bloomberg',
                'published_at': (datetime.now(timezone.utc) - timedelta(hours=2)).isoformat(),
                'url': 'https://example.com/news/article2',
                'category': 'market'
            },
            {
                'title': 'Bitcoin Surges Past $45,000 Amid ETF Optimism',
                'summary': 'Cryptocurrency markets show renewed strength as institutional adoption grows and regulatory clarity improves.',
                'source': 'CoinDesk',
                'published_at': (datetime.now(timezone.utc) - timedelta(hours=4)).isoformat(),
                'url': 'https://example.com/news/article3',
                'category': 'crypto'
            },
            {
                'title': 'Q4 Earnings Season: Tech Giants Beat Expectations',
                'summary': 'Apple, Microsoft, and Google report strong quarterly results, driving broader market optimism.',
                'source': 'CNBC',
                'published_at': (datetime.now(timezone.utc) - timedelta(hours=6)).isoformat(),
                'url': 'https://example.com/news/article4',
                'category': 'earnings'
            },
            {
                'title': 'Energy Sector Outlook: Renewable Investment Surge',
                'summary': 'Clean energy stocks gain momentum as government incentives and corporate commitments drive growth.',
                'source': 'Reuters',
                'published_at': (datetime.now(timezone.utc) - timedelta(hours=8)).isoformat(),
                'url': 'https://example.com/news/article5',
                'category': 'market'
            }
        ]

        # Filter by query if provided
        if query:
            query_lower = query.lower()
            filtered_news = [
                news for news in mock_news
                if query_lower in news['title'].lower() or query_lower in news['summary'].lower()
            ]
        else:
            filtered_news = mock_news

        # Apply limit
        return filtered_news[:limit]

    def _categorize_news(self, title: str, summary: str) -> str:
        """Categorize news based on content."""
        content = f"{title} {summary}".lower()

        if any(word in content for word in ['bitcoin', 'crypto', 'ethereum', 'blockchain']):
            return 'crypto'
        elif any(word in content for word in ['earnings', 'quarterly', 'revenue', 'profit']):
            return 'earnings'
        elif any(word in content for word in ['fed', 'federal reserve', 'interest rate', 'inflation']):
            return 'economy'
        else:
            return 'market'

    def get_news(self, query: str = None, limit: int = 10) -> List[Dict]:
        """
        Fetch financial news from available sources.

        Args:
            query: Search query for news
            limit: Maximum number of news items to return

        Returns:
            List of news items with normalized data
        """
        try:
            logger.info(f"Fetching news for query: {query}, limit: {limit}")

            news_items = []

            # Try real APIs first
            if not self.use_mock_data:
                # Try NewsAPI
                news_items.extend(self._fetch_from_news_api(query, limit))

                # Try Alpha Vantage if we need more items
                if len(news_items) < limit:
                    remaining_limit = limit - len(news_items)
                    alpha_news = self._fetch_from_alpha_vantage(query, remaining_limit)
                    news_items.extend(alpha_news)

            # Fall back to mock data if no real data or not enough
            if len(news_items) < limit:
                mock_limit = limit - len(news_items)
                mock_news = self._get_mock_news(query, mock_limit)
                news_items.extend(mock_news)

            # Normalize and deduplicate news items
            normalized_items = self._normalize_news_data(news_items)

            # Cache to database
            self._cache_news_data(normalized_items)

            logger.info(f"Successfully fetched {len(normalized_items)} news items")
            return normalized_items

        except Exception as e:
            logger.error(f"Error fetching news: {e}")
            # Return mock data as fallback
            return self._get_mock_news(query, limit)

    def _normalize_news_data(self, news_items: List[Dict]) -> List[Dict]:
        """Normalize news data format."""
        normalized_items = []

        for item in news_items:
            try:
                # Parse published date
                if isinstance(item['published_at'], str):
                    published_at = datetime.fromisoformat(item['published_at'].replace('Z', '+00:00'))
                else:
                    published_at = item['published_at']

                # Ensure UTC timezone
                if published_at.tzinfo is None:
                    published_at = published_at.replace(tzinfo=timezone.utc)
                else:
                    published_at = published_at.astimezone(timezone.utc)

                # Generate content hash for deduplication
                content_hash = self._generate_content_hash(
                    item['title'], item['summary'], item['source']
                )

                normalized_item = {
                    'id': content_hash[:8],  # Use first 8 chars of hash as ID
                    'title': item['title'].strip(),
                    'summary': item['summary'].strip(),
                    'source': item['source'].strip(),
                    'published_at': published_at,
                    'category': item.get('category', 'market'),
                    'url': item.get('url', ''),
                    'content_hash': content_hash
                }

                normalized_items.append(normalized_item)

            except Exception as e:
                logger.warning(f"Error normalizing news item: {e}")
                continue

        return normalized_items

    def _cache_news_data(self, news_items: List[Dict]):
        """Cache news data to database."""
        try:
            conn = self._get_db_connection()
            cursor = conn.cursor()

            cached_count = 0
            for item in news_items:
                try:
                    # Check if news already exists (by content hash)
                    cursor.execute("""
                        SELECT id FROM news_cache WHERE content_hash = ?
                    """, (item['content_hash'],))

                    if not cursor.fetchone():
                        # Insert new news item
                        cursor.execute("""
                            INSERT INTO news_cache
                            (news_id, title, summary, source, published_at, category, url, content_hash)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """, (
                            item['id'],
                            item['title'],
                            item['summary'],
                            item['source'],
                            item['published_at'],
                            item['category'],
                            item['url'],
                            item['content_hash']
                        ))
                        cached_count += 1

                except sqlite3.Error as e:
                    logger.warning(f"Database error caching news item: {e}")
                    continue

            conn.commit()
            logger.info(f"Cached {cached_count} new news items")

        except sqlite3.Error as e:
            logger.error(f"Database error caching news data: {e}")
        finally:
            conn.close()

    def get_cached_news(self, query: str = None, limit: int = 10) -> List[Dict]:
        """Get cached news from database."""
        try:
            conn = self._get_db_connection()
            cursor = conn.cursor()

            if query:
                # Search in cached news
                cursor.execute("""
                    SELECT * FROM news_cache
                    WHERE (title LIKE ? OR summary LIKE ?)
                    AND published_at > datetime('now', '-{} hours')
                    ORDER BY published_at DESC
                    LIMIT ?
                """.format(self.cache_ttl_hours), (f'%{query}%', f'%{query}%', limit))
            else:
                # Get recent news
                cursor.execute("""
                    SELECT * FROM news_cache
                    WHERE published_at > datetime('now', '-{} hours')
                    ORDER BY published_at DESC
                    LIMIT ?
                """.format(self.cache_ttl_hours), (limit,))

            rows = cursor.fetchall()
            news_items = [dict(row) for row in rows]

            return news_items

        except sqlite3.Error as e:
            logger.error(f"Database error getting cached news: {e}")
            return []
        finally:
            conn.close()

    def refresh_news_cache(self):
        """Refresh news cache by fetching new articles."""
        try:
            logger.info("Refreshing news cache")

            # Fetch news for common financial topics
            topics = ['federal reserve', 'earnings', 'stock market', 'cryptocurrency']

            for topic in topics:
                try:
                    news_items = self.get_news(query=topic, limit=5)
                    logger.info(f"Refreshed cache for topic: {topic} ({len(news_items)} items)")
                except Exception as e:
                    logger.error(f"Error refreshing cache for topic {topic}: {e}")

            logger.info("News cache refresh completed")

        except Exception as e:
            logger.error(f"Error refreshing news cache: {e}")

    def get_news_summary(self, days: int = 7) -> Dict:
        """Get summary of news activity over specified days."""
        try:
            conn = self._get_db_connection()
            cursor = conn.cursor()

            # Get news count by category
            cursor.execute("""
                SELECT category, COUNT(*) as count
                FROM news_cache
                WHERE published_at > datetime('now', '-{} days')
                GROUP BY category
            """.format(days))

            category_counts = dict(cursor.fetchall())

            # Get total news count
            cursor.execute("""
                SELECT COUNT(*) as total
                FROM news_cache
                WHERE published_at > datetime('now', '-{} days')
            """.format(days))

            total_count = cursor.fetchone()['total']

            return {
                'total_articles': total_count,
                'category_breakdown': category_counts,
                'period_days': days,
                'last_updated': datetime.now(timezone.utc)
            }

        except sqlite3.Error as e:
            logger.error(f"Database error getting news summary: {e}")
            return {}
        finally:
            conn.close()
