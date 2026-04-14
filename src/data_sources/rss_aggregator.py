"""
RSS 新闻聚合器 - 整合 8+ 权威财经媒体
"""
import time
import re
from typing import Optional
from datetime import datetime, timezone

import feedparser
import requests

from config.settings import settings
from src.data_sources.base import NewsArticle
from src.utils.cache import cache
from src.utils.logger import logger


class RSSAggregator:
    """RSS 新闻聚合器"""

    # 美股公司名称到代码的映射（用于新闻关联）
    COMPANY_MAP = {
        "apple": "AAPL", "microsoft": "MSFT", "nvidia": "NVDA",
        "google": "GOOGL", "alphabet": "GOOGL", "amazon": "AMZN",
        "meta": "META", "facebook": "META", "tesla": "TSLA",
        "broadcom": "AVGO", "salesforce": "CRM", "amd": "AMD",
        "netflix": "NFLX", "oracle": "ORCL",
        "jpmorgan": "JPM", "goldman sachs": "GS", "bank of america": "BAC",
        "visa": "V", "mastercard": "MA", "morgan stanley": "MS",
        "blackrock": "BLK", "american express": "AXP",
        "coca-cola": "KO", "pepsico": "PEP", "costco": "COST",
        "walmart": "WMT", "mcdonald": "MCD",
        "unitedhealth": "UNH", "johnson & johnson": "JNJ", "pfizer": "PFE",
        "eli lilly": "LLY", "abbvie": "ABBV",
        "exxon": "XOM", "chevron": "CVX", "caterpillar": "CAT", "boeing": "BA",
        "disney": "DIS", "uber": "UBER", "block": "SQ",
    }

    def __init__(self):
        self.feeds = self._load_feeds()
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (compatible; FinanceAI/1.0)"
        })

    def _load_feeds(self) -> list[dict]:
        """从配置加载 RSS 源"""
        feeds = []
        rss_config = settings.news_config.get("rss_feeds", [])
        for feed in rss_config:
            if feed.get("enabled", True):
                feeds.append(feed)
        return feeds

    def _extract_symbols(self, text: str) -> list[str]:
        """从文本中提取相关股票代码"""
        symbols = set()
        text_lower = text.lower()

        # 直接匹配股票代码（如 $AAPL 或 AAPL）
        code_pattern = re.findall(r'\$?([A-Z]{2,5})\b', text)
        all_symbols = settings.get_all_symbols()
        for code in code_pattern:
            if code in all_symbols:
                symbols.add(code)

        # 匹配公司名称
        for name, symbol in self.COMPANY_MAP.items():
            if name in text_lower:
                symbols.add(symbol)

        return list(symbols)

    def fetch_feed(self, feed_config: dict) -> list[NewsArticle]:
        """抓取单个 RSS 源"""
        cache_key = f"rss:{feed_config['name']}"
        cached = cache.get(cache_key)
        if cached:
            return [NewsArticle(**a) for a in cached]

        articles = []
        try:
            feed = feedparser.parse(feed_config["url"])

            for entry in feed.entries[:20]:
                title = entry.get("title", "")
                url = entry.get("link", "")
                summary = entry.get("summary", "")
                published = entry.get("published", "") or entry.get("updated", "")

                # 提取股票关联
                text = f"{title} {summary}"
                symbols = self._extract_symbols(text)

                article = NewsArticle(
                    title=title,
                    url=url,
                    source=feed_config["name"],
                    summary=self._clean_html(summary),
                    published_at=published,
                    category=feed_config.get("category", ""),
                    symbols=symbols,
                )
                articles.append(article)

            cache.set(cache_key, [a.to_dict() for a in articles], settings.cache_expire_news)
            logger.debug(f"RSS [{feed_config['name']}]: 获取 {len(articles)} 条新闻")

        except Exception as e:
            logger.error(f"RSS [{feed_config['name']}] 抓取失败: {e}")

        return articles

    def get_all_news(self, limit: int = 100) -> list[NewsArticle]:
        """从所有 RSS 源获取新闻"""
        all_articles = []
        seen_titles = set()

        for feed_config in self.feeds:
            articles = self.fetch_feed(feed_config)
            for article in articles:
                # 去重
                title_key = article.title.strip()[:80]
                if title_key in seen_titles:
                    continue
                seen_titles.add(title_key)
                all_articles.append(article)

        # 按发布时间排序
        all_articles.sort(key=lambda x: x.published_at, reverse=True)
        return all_articles[:limit]

    def get_news_by_symbols(self, symbols: list[str], limit: int = 50) -> list[NewsArticle]:
        """获取与指定股票相关的新闻"""
        all_news = self.get_all_news(limit=200)
        symbol_set = {s.upper() for s in symbols}

        filtered = [
            a for a in all_news
            if any(s.upper() in symbol_set for s in a.symbols)
        ]
        return filtered[:limit]

    def _clean_html(self, html: str) -> str:
        """清理 HTML 标签"""
        clean = re.sub(r'<[^>]+>', '', html)
        clean = re.sub(r'\s+', ' ', clean).strip()
        return clean[:500]  # 限制长度
