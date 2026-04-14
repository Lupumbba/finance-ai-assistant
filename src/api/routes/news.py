"""
News endpoints -- GET /api/news, GET /api/news/sentiment
"""
from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from src.api.models import NewsItem
from src.data_sources.rss_aggregator import RSSAggregator
from src.data_sources.finnhub_client import FinnhubClient
from src.data_sources.yfinance_client import YFinanceClient
from src.analysis.news_processor import news_processor
from config.settings import settings
from src.utils.logger import logger

router = APIRouter(prefix="/api", tags=["news"])


@router.get("/news", response_model=list[NewsItem])
async def get_news(
    limit: int = Query(50, ge=1, le=200, description="Maximum number of articles"),
    symbol: Optional[str] = Query(None, description="Filter by stock symbol (e.g. AAPL)"),
):
    """
    Get the latest financial news articles.

    Aggregates news from RSS feeds and Finnhub, runs sentiment
    analysis, and returns the results.  Optionally filter by symbol.
    """
    try:
        rss = RSSAggregator()
        finnhub = FinnhubClient()
        yf_client = YFinanceClient()

        # Collect from all sources
        rss_news = rss.get_all_news(limit=200)

        finnhub_news: list = []
        if finnhub.api_key:
            target_symbols = [symbol] if symbol else settings.get_all_symbols()
            finnhub_news = finnhub.get_news(target_symbols, limit=100)

        yf_news: list = []
        if symbol:
            yf_news = yf_client.get_news(symbols=[symbol], limit=50)

        # Aggregate and analyse
        all_news = news_processor.aggregate_news(
            finnhub_news=finnhub_news,
            rss_news=rss_news,
            yf_news=yf_news,
        )
        all_news = news_processor.analyze_sentiments(all_news)

        # Filter by symbol if requested
        if symbol:
            all_news = news_processor.get_news_for_symbol(symbol, all_news)

        return [
            NewsItem(
                title=a.title,
                source=a.source,
                url=a.url,
                published_at=a.published_at,
                sentiment_label=a.sentiment_label,
                symbols=a.symbols,
            )
            for a in all_news[:limit]
        ]

    except Exception as exc:
        logger.error("Failed to fetch news: %s", exc)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to fetch news: {exc}",
        )


@router.get("/news/sentiment")
async def get_sentiment(
    symbol: str = Query(..., description="Stock symbol (e.g. AAPL)"),
):
    """
    Get aggregated sentiment analysis for a specific stock symbol.

    Returns positive/negative/neutral counts and an overall label.
    """
    try:
        rss = RSSAggregator()
        finnhub = FinnhubClient()

        related_news = rss.get_news_by_symbols([symbol], limit=100)

        if finnhub.api_key:
            finnhub_news = finnhub.get_news(symbols=[symbol], limit=50)
            related_news = news_processor.aggregate_news(
                rss_news=related_news,
                finnhub_news=finnhub_news,
            )

        related_news = news_processor.analyze_sentiments(related_news)
        sentiment = news_processor.get_symbol_sentiment(symbol, related_news)

        return sentiment

    except Exception as exc:
        logger.error("Failed to get sentiment for %s: %s", symbol, exc)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get sentiment for {symbol}: {exc}",
        )
