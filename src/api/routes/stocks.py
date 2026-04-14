"""
Stock endpoints -- GET /api/stocks, GET /api/stocks/{symbol}, GET /api/stocks/{symbol}/history
"""
from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from src.api.models import StockInfo
from src.data_sources.yfinance_client import YFinanceClient
from src.data_sources.finnhub_client import FinnhubClient
from src.data_sources.rss_aggregator import RSSAggregator
from src.analysis.news_processor import news_processor
from src.analysis.technical import TechnicalAnalyzer
from src.analysis.report_generator import report_generator
from config.settings import settings
from src.utils.logger import logger

router = APIRouter(prefix="/api", tags=["stocks"])


@router.get("/stocks", response_model=list[StockInfo])
async def get_stocks():
    """
    Get all tracked stocks with current quotes.

    Returns a list of every stock configured in stocks.yaml along
    with its latest price, change, volume, and basic fundamentals.
    """
    try:
        symbols = settings.get_all_symbols()
        yf_client = YFinanceClient()
        finnhub = FinnhubClient()

        quotes = yf_client.get_quotes(symbols)
        if not quotes and finnhub.api_key:
            quotes = finnhub.get_quotes(symbols)

        if not quotes:
            raise HTTPException(
                status_code=503,
                detail="Unable to fetch stock quotes. "
                       "Check network connectivity or API key configuration.",
            )

        # Enrich with sentiment and technical signal
        rss = RSSAggregator()
        rss_news = rss.get_all_news(limit=200)
        rss_news = news_processor.analyze_sentiments(rss_news)

        result: list[StockInfo] = []
        for quote in quotes:
            sentiment = news_processor.get_symbol_sentiment(quote.symbol, rss_news)

            # Quick technical signal from available quote data
            technical_signal = "neutral"
            hist = yf_client.get_historical(quote.symbol, period="3mo")
            if hist and hist.closes:
                indicators = TechnicalAnalyzer.calculate(hist.closes, hist.volumes)
                technical_signal = indicators.signal

            result.append(
                StockInfo(
                    symbol=quote.symbol,
                    name=quote.name,
                    price=quote.price,
                    change=quote.change,
                    change_percent=quote.change_percent,
                    volume=quote.volume,
                    market_cap=quote.market_cap,
                    pe_ratio=quote.pe_ratio,
                    sentiment=sentiment,
                    technical_signal=technical_signal,
                )
            )

        return result

    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Failed to fetch stocks: %s", exc)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to fetch stocks: {exc}",
        )


@router.get("/stocks/{symbol}", response_model=StockInfo)
async def get_stock(symbol: str):
    """
    Get detailed information for a single stock.

    Includes quote data, sentiment analysis, technical indicators,
    and a recommendation.
    """
    try:
        symbol = symbol.upper()
        yf_client = YFinanceClient()
        finnhub = FinnhubClient()

        quote = yf_client.get_quote(symbol)
        if not quote and finnhub.api_key:
            quote = finnhub.get_quote(symbol)

        if not quote:
            raise HTTPException(
                status_code=404,
                detail=f"Stock '{symbol}' not found or data unavailable.",
            )

        # Sentiment
        rss = RSSAggregator()
        rss_news = rss.get_all_news(limit=200)
        rss_news = news_processor.analyze_sentiments(rss_news)
        sentiment = news_processor.get_symbol_sentiment(symbol, rss_news)

        # Technical indicators
        technical_signal = "neutral"
        technical_data = None
        hist = yf_client.get_historical(symbol, period="3mo")
        if hist and hist.closes:
            indicators = TechnicalAnalyzer.calculate(hist.closes, hist.volumes)
            indicators.symbol = symbol
            technical_signal = indicators.signal
            technical_data = indicators

        # Recommendation
        recommendation = report_generator._generate_recommendation(
            quote, sentiment, technical_data
        )

        return StockInfo(
            symbol=quote.symbol,
            name=quote.name,
            price=quote.price,
            change=quote.change,
            change_percent=quote.change_percent,
            volume=quote.volume,
            market_cap=quote.market_cap,
            pe_ratio=quote.pe_ratio,
            sentiment=sentiment,
            technical_signal=technical_signal,
            recommendation=recommendation,
        )

    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Failed to fetch stock %s: %s", symbol, exc)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to fetch stock {symbol}: {exc}",
        )


@router.get("/stocks/{symbol}/history")
async def get_stock_history(
    symbol: str,
    period: str = Query("3mo", description="Time period (e.g. 1mo, 3mo, 6mo, 1y)"),
):
    """
    Get historical price data for a stock.

    Returns arrays of dates, OHLC prices, and volumes.
    """
    try:
        symbol = symbol.upper()
        yf_client = YFinanceClient()

        hist = yf_client.get_historical(symbol, period=period)
        if not hist or not hist.closes:
            raise HTTPException(
                status_code=404,
                detail=f"No historical data available for '{symbol}' "
                       f"with period '{period}'.",
            )

        return hist.to_dict()

    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Failed to fetch history for %s: %s", symbol, exc)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to fetch history for {symbol}: {exc}",
        )
