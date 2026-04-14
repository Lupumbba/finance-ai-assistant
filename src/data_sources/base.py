"""
数据源抽象基类
"""
from abc import ABC, abstractmethod
from typing import Any
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class StockQuote:
    """股票行情数据"""
    symbol: str
    name: str = ""
    price: float = 0.0
    change: float = 0.0
    change_percent: float = 0.0
    open: float = 0.0
    high: float = 0.0
    low: float = 0.0
    close: float = 0.0
    volume: int = 0
    prev_close: float = 0.0
    market_cap: float = 0.0
    pe_ratio: float = 0.0
    timestamp: str = ""
    source: str = ""

    def to_dict(self) -> dict:
        return {
            "symbol": self.symbol,
            "name": self.name,
            "price": self.price,
            "change": self.change,
            "change_percent": self.change_percent,
            "open": self.open,
            "high": self.high,
            "low": self.low,
            "close": self.close,
            "volume": self.volume,
            "prev_close": self.prev_close,
            "market_cap": self.market_cap,
            "pe_ratio": self.pe_ratio,
            "timestamp": self.timestamp,
            "source": self.source,
        }


@dataclass
class NewsArticle:
    """新闻文章"""
    title: str
    url: str = ""
    source: str = ""
    summary: str = ""
    published_at: str = ""
    category: str = ""
    symbols: list = field(default_factory=list)
    sentiment_score: float = 0.0  # -1.0 到 1.0
    sentiment_label: str = ""  # positive / negative / neutral

    def to_dict(self) -> dict:
        return {
            "title": self.title,
            "url": self.url,
            "source": self.source,
            "summary": self.summary,
            "published_at": self.published_at,
            "category": self.category,
            "symbols": self.symbols,
            "sentiment_score": self.sentiment_score,
            "sentiment_label": self.sentiment_label,
        }


@dataclass
class HistoricalData:
    """历史行情数据"""
    symbol: str
    dates: list = field(default_factory=list)
    opens: list = field(default_factory=list)
    highs: list = field(default_factory=list)
    lows: list = field(default_factory=list)
    closes: list = field(default_factory=list)
    volumes: list = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "symbol": self.symbol,
            "dates": self.dates,
            "opens": self.opens,
            "highs": self.highs,
            "lows": self.lows,
            "closes": self.closes,
            "volumes": self.volumes,
        }


class DataSourceBase(ABC):
    """数据源抽象基类"""

    @abstractmethod
    def get_quote(self, symbol: str) -> StockQuote:
        """获取单只股票实时行情"""
        pass

    @abstractmethod
    def get_quotes(self, symbols: list[str]) -> list[StockQuote]:
        """批量获取股票行情"""
        pass

    @abstractmethod
    def get_historical(self, symbol: str, period: str = "1mo") -> HistoricalData:
        """获取历史行情数据"""
        pass

    @abstractmethod
    def get_news(self, symbols: list[str] = None, limit: int = 50) -> list[NewsArticle]:
        """获取相关新闻"""
        pass
