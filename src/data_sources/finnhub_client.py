"""
Finnhub API 客户端 - 实时行情 + 公司新闻
"""
import time
from typing import Optional

import finnhub
import requests

from config.settings import settings
from src.data_sources.base import (
    DataSourceBase, StockQuote, NewsArticle, HistoricalData
)
from src.utils.cache import cache
from src.utils.logger import logger


class FinnhubClient(DataSourceBase):
    """Finnhub API 数据源"""

    def __init__(self):
        self.api_key = settings.finnhub_api_key
        if not self.api_key:
            logger.warning("Finnhub API Key 未配置，Finnhub 数据源不可用")
        self.client = finnhub.Client(api_key=self.api_key)
        self.base_url = "https://finnhub.io/api/v1"
        self._last_request = 0
        self._min_interval = 1.0  # 最小请求间隔（秒）

    def _rate_limit(self):
        """速率限制"""
        elapsed = time.time() - self._last_request
        if elapsed < self._min_interval:
            time.sleep(self._min_interval - elapsed)
        self._last_request = time.time()

    def get_quote(self, symbol: str) -> Optional[StockQuote]:
        """获取单只股票实时行情"""
        cache_key = f"finnhub:quote:{symbol}"
        cached = cache.get(cache_key)
        if cached:
            return StockQuote(**cached)

        if not self.api_key:
            return None

        try:
            self._rate_limit()
            data = self.client.quote(symbol)

            quote = StockQuote(
                symbol=symbol,
                name=settings.get_stock_name(symbol),
                price=float(data.get("c", 0)),  # 当前价
                change=float(data.get("d", 0)),  # 涨跌额
                change_percent=float(data.get("dp", 0)),  # 涨跌幅%
                high=float(data.get("h", 0)),  # 今日最高
                low=float(data.get("l", 0)),  # 今日最低
                open=float(data.get("o", 0)),  # 今日开盘
                prev_close=float(data.get("pc", 0)),  # 昨收
                timestamp=str(data.get("t", "")),
                source="finnhub",
            )
            cache.set(cache_key, quote.to_dict(), settings.cache_expire_quotes)
            return quote

        except Exception as e:
            logger.error(f"Finnhub 获取 {symbol} 行情失败: {e}")
            return None

    def get_quotes(self, symbols: list[str]) -> list[StockQuote]:
        """批量获取股票行情"""
        quotes = []
        for symbol in symbols:
            quote = self.get_quote(symbol)
            if quote:
                quotes.append(quote)
        return quotes

    def get_historical(self, symbol: str, period: str = "1mo") -> Optional[HistoricalData]:
        """获取历史行情（使用 candle 端点）"""
        cache_key = f"finnhub:historical:{symbol}:{period}"
        cached = cache.get(cache_key)
        if cached:
            return HistoricalData(**cached)

        if not self.api_key:
            return None

        # 将 period 转换为 Finnhub 的 resolution 和 count
        resolution_map = {
            "5d": ("5", 78),     # 5分钟K线
            "1mo": ("D", 30),    # 日K线
            "3mo": ("D", 90),
            "6mo": ("D", 180),
            "1y": ("W", 52),     # 周K线
        }
        resolution, count = resolution_map.get(period, ("D", 30))

        try:
            self._rate_limit()
            # 计算时间范围
            now = int(time.time())
            if resolution == "5":
                from_time = now - 5 * 24 * 3600
            elif resolution == "D":
                from_time = now - int(period.rstrip("mo")) * 30 * 24 * 3600
            else:
                from_time = now - 365 * 24 * 3600

            data = self.client.stock_candles(
                symbol, resolution, from_time, now
            )

            if data.get("s") != "ok":
                logger.warning(f"Finnhub 历史数据 {symbol} 不可用: {data.get('s')}")
                return None

            hist = HistoricalData(
                symbol=symbol,
                dates=[str(ts) for ts in data.get("t", [])],
                opens=data.get("o", []),
                highs=data.get("h", []),
                lows=data.get("l", []),
                closes=data.get("c", []),
                volumes=[int(v) for v in data.get("v", [])],
            )
            cache.set(cache_key, hist.to_dict(), settings.cache_expire_quotes)
            return hist

        except Exception as e:
            logger.error(f"Finnhub 获取 {symbol} 历史数据失败: {e}")
            return None

    def get_news(self, symbols: list[str] = None, limit: int = 50) -> list[NewsArticle]:
        """获取公司新闻"""
        cache_key = "finnhub:news:latest"
        cached = cache.get(cache_key)
        if cached:
            articles = [NewsArticle(**a) for a in cached]
            if symbols:
                articles = [a for a in articles if any(
                    s.upper() in [sym.upper() for sym in a.symbols]
                    for s in symbols
                )]
            return articles[:limit]

        if not self.api_key:
            return []

        try:
            self._rate_limit()
            # 获取过去7天的新闻
            to_time = int(time.time())
            from_time = to_time - 7 * 24 * 3600

            data = self.client.company_news("", from_time, to_time)

            articles = []
            for item in data[:limit]:
                article = NewsArticle(
                    title=item.get("headline", ""),
                    url=item.get("url", ""),
                    source=item.get("source", "Finnhub"),
                    summary=item.get("summary", ""),
                    published_at=str(item.get("datetime", "")),
                    category=item.get("category", ""),
                    symbols=item.get("related", "").split(",") if item.get("related") else [],
                )
                articles.append(article)

            cache.set(cache_key, [a.to_dict() for a in articles], settings.cache_expire_news)
            return articles

        except Exception as e:
            logger.error(f"Finnhub 获取新闻失败: {e}")
            return []

    def get_company_profile(self, symbol: str) -> Optional[dict]:
        """获取公司基本信息"""
        cache_key = f"finnhub:profile:{symbol}"
        cached = cache.get(cache_key)
        if cached:
            return cached

        if not self.api_key:
            return None

        try:
            self._rate_limit()
            data = self.client.company_profile2(symbol=symbol)
            cache.set(cache_key, data, 86400)  # 24小时缓存
            return data
        except Exception as e:
            logger.error(f"Finnhub 获取 {symbol} 公司信息失败: {e}")
            return None
