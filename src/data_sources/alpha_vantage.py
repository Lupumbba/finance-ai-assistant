"""
Alpha Vantage 客户端 - 新闻情感评分
"""
import time
from typing import Optional

import requests

from config.settings import settings
from src.data_sources.base import NewsArticle
from src.utils.cache import cache
from src.utils.logger import logger


class AlphaVantageClient:
    """Alpha Vantage API 客户端（新闻情感分析）"""

    BASE_URL = "https://www.alphavantage.co/query"

    def __init__(self):
        self.api_key = settings.alpha_vantage_api_key
        if not self.api_key:
            logger.warning("Alpha Vantage API Key 未配置")

    def get_news_sentiment(self, symbol: str, limit: int = 50) -> list[NewsArticle]:
        """获取股票相关新闻及情感评分"""
        cache_key = f"av:news:{symbol}"
        cached = cache.get(cache_key)
        if cached:
            return [NewsArticle(**a) for a in cached]

        if not self.api_key:
            return []

        try:
            params = {
                "function": "NEWS_SENTIMENT",
                "tickers": symbol,
                "limit": limit,
                "apikey": self.api_key,
            }
            resp = requests.get(self.BASE_URL, params=params, timeout=30)
            resp.raise_for_status()
            data = resp.json()

            articles = []
            for item in data.get("feed", []):
                sentiment_data = {}
                for ticker_data in item.get("ticker_sentiment", []):
                    if ticker_data.get("ticker", "").upper() == symbol.upper():
                        sentiment_data = ticker_data
                        break

                article = NewsArticle(
                    title=item.get("title", ""),
                    url=item.get("url", ""),
                    source=item.get("source", "Alpha Vantage"),
                    summary=item.get("summary", ""),
                    published_at=item.get("time_published", ""),
                    category=item.get("overall_sentiment_label", ""),
                    symbols=[symbol],
                    sentiment_score=float(sentiment_data.get("ticker_sentiment_score", 0)),
                    sentiment_label=sentiment_data.get("ticker_sentiment_label", "neutral"),
                )
                articles.append(article)

            cache.set(cache_key, [a.to_dict() for a in articles], settings.cache_expire_news)
            return articles

        except Exception as e:
            logger.error(f"Alpha Vantage 获取 {symbol} 新闻情感失败: {e}")
            return []

    def get_market_sentiment(self, symbol: str) -> dict:
        """获取市场整体情感"""
        if not self.api_key:
            return {}

        try:
            params = {
                "function": "NEWS_SENTIMENT",
                "tickers": symbol,
                "limit": 10,
                "apikey": self.api_key,
            }
            resp = requests.get(self.BASE_URL, params=params, timeout=30)
            data = resp.json()

            return {
                "symbol": symbol,
                "overall_sentiment": data.get("overall_sentiment_label", ""),
                "bearish_percent": data.get("bearish_percent", 0),
                "bullish_percent": data.get("bullish_percent", 0),
                "neutral_percent": data.get("neutral_percent", 0),
            }
        except Exception as e:
            logger.error(f"Alpha Vantage 获取市场情感失败: {e}")
            return {}
