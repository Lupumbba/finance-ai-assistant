"""
Yahoo Finance 客户端 - 历史数据 + 新闻
"""
from typing import Optional
from datetime import datetime, timedelta

import yfinance as yf

from config.settings import settings
from src.data_sources.base import (
    DataSourceBase, StockQuote, NewsArticle, HistoricalData
)
from src.utils.cache import cache
from src.utils.logger import logger


class YFinanceClient(DataSourceBase):
    """Yahoo Finance 数据源（历史数据 + 补充行情）"""

    def get_quote(self, symbol: str) -> Optional[StockQuote]:
        """获取单只股票行情"""
        cache_key = f"yfinance:quote:{symbol}"
        cached = cache.get(cache_key)
        if cached:
            return StockQuote(**cached)

        try:
            ticker = yf.Ticker(symbol)
            info = ticker.info
            fast_info = ticker.fast_info

            price = fast_info.last_price or info.get("currentPrice", 0)
            prev_close = info.get("previousClose", 0)
            change = price - prev_close
            change_percent = (change / prev_close * 100) if prev_close else 0

            quote = StockQuote(
                symbol=symbol,
                name=info.get("shortName", info.get("longName", symbol)),
                price=round(price, 2),
                change=round(change, 2),
                change_percent=round(change_percent, 2),
                high=info.get("dayHigh", info.get("regularMarketDayHigh", 0)),
                low=info.get("dayLow", info.get("regularMarketDayLow", 0)),
                open=info.get("open", info.get("regularMarketOpen", 0)),
                close=info.get("regularMarketPreviousClose", prev_close),
                volume=info.get("volume", info.get("regularMarketVolume", 0)),
                prev_close=prev_close,
                market_cap=info.get("marketCap", 0),
                pe_ratio=info.get("trailingPE", info.get("forwardPE", 0)),
                timestamp=datetime.now().isoformat(),
                source="yfinance",
            )
            cache.set(cache_key, quote.to_dict(), settings.cache_expire_quotes)
            return quote

        except Exception as e:
            logger.error(f"yfinance 获取 {symbol} 行情失败: {e}")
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
        """获取历史行情数据"""
        cache_key = f"yfinance:historical:{symbol}:{period}"
        cached = cache.get(cache_key)
        if cached:
            return HistoricalData(**cached)

        try:
            ticker = yf.Ticker(symbol)
            hist = ticker.history(period=period)

            if hist.empty:
                logger.warning(f"yfinance: {symbol} 无历史数据")
                return None

            hist_data = HistoricalData(
                symbol=symbol,
                dates=[d.strftime("%Y-%m-%d") for d in hist.index],
                opens=hist["Open"].tolist(),
                highs=hist["High"].tolist(),
                lows=hist["Low"].tolist(),
                closes=hist["Close"].tolist(),
                volumes=hist["Volume"].tolist(),
            )
            cache.set(cache_key, hist_data.to_dict(), settings.cache_expire_quotes)
            return hist_data

        except Exception as e:
            logger.error(f"yfinance 获取 {symbol} 历史数据失败: {e}")
            return None

    def get_news(self, symbols: list[str] = None, limit: int = 50) -> list[NewsArticle]:
        """获取 Yahoo Finance 新闻"""
        all_news = []
        seen_urls = set()

        target_symbols = symbols or settings.get_all_symbols()

        for symbol in target_symbols[:10]:  # 限制查询数量
            try:
                ticker = yf.Ticker(symbol)
                news = ticker.news

                for item in (news or [])[:10]:
                    url = item.get("link", "")
                    if url in seen_urls:
                        continue
                    seen_urls.add(url)

                    article = NewsArticle(
                        title=item.get("title", ""),
                        url=url,
                        source=item.get("publisher", "Yahoo Finance"),
                        summary=item.get("title", ""),  # yfinance 通常只有标题
                        published_at=str(item.get("providerPublishTime", "")),
                        category="",
                        symbols=[symbol],
                    )
                    all_news.append(article)

            except Exception as e:
                logger.debug(f"yfinance 获取 {symbol} 新闻失败: {e}")

        # 按时间排序
        all_news.sort(key=lambda x: x.published_at, reverse=True)
        return all_news[:limit]

    def get_technical_info(self, symbol: str) -> Optional[dict]:
        """获取技术指标信息"""
        try:
            ticker = yf.Ticker(symbol)
            info = ticker.info
            return {
                "symbol": symbol,
                "fifty_day_avg": info.get("fiftyDayAverage", 0),
                "two_hundred_day_avg": info.get("twoHundredDayAverage", 0),
                "fifty_two_week_high": info.get("fiftyTwoWeekHigh", 0),
                "fifty_two_week_low": info.get("fiftyTwoWeekLow", 0),
                "average_volume": info.get("averageVolume", 0),
                "beta": info.get("beta", 0),
                "dividend_yield": info.get("dividendYield", 0),
                "earnings_growth": info.get("earningsGrowth", 0),
                "revenue_growth": info.get("revenueGrowth", 0),
            }
        except Exception as e:
            logger.error(f"yfinance 获取 {symbol} 技术信息失败: {e}")
            return None
