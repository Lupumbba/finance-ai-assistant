"""
Daily report endpoint -- GET /api/daily
"""
from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from src.api.models import DailyReportResponse
from src.data_sources.yfinance_client import YFinanceClient
from src.data_sources.finnhub_client import FinnhubClient
from src.data_sources.rss_aggregator import RSSAggregator
from src.analysis.news_processor import news_processor
from src.analysis.technical import TechnicalAnalyzer
from src.analysis.report_generator import report_generator
from src.ai import get_ai_model
from config.settings import settings
from src.utils.logger import logger

router = APIRouter(prefix="/api", tags=["daily"])


@router.get("/daily", response_model=DailyReportResponse)
async def get_daily_report(
    use_ai: bool = Query(True, description="Whether to include AI-generated advice"),
):
    """
    Generate a daily investment report.

    Aggregates stock quotes, news, technical indicators, and optionally
    AI-generated investment advice into a single structured report.
    """
    try:
        # 1. Fetch stock quotes
        symbols = settings.get_all_symbols()
        yf_client = YFinanceClient()
        finnhub = FinnhubClient()

        quotes = yf_client.get_quotes(symbols)
        if not quotes and finnhub.api_key:
            quotes = finnhub.get_quotes(symbols)

        if not quotes:
            raise HTTPException(
                status_code=503,
                detail="Unable to fetch stock quote data. "
                       "Please check network connectivity or API key configuration.",
            )

        # 2. Fetch and aggregate news
        rss = RSSAggregator()
        rss_news = rss.get_all_news(limit=100)

        finnhub_news: list = []
        if finnhub.api_key:
            finnhub_news = finnhub.get_news(symbols, limit=50)

        all_news = news_processor.aggregate_news(
            finnhub_news=finnhub_news,
            rss_news=rss_news,
        )
        all_news = news_processor.analyze_sentiments(all_news)

        # 3. Compute technical indicators
        technical_data = {}
        for quote in quotes:
            hist = yf_client.get_historical(quote.symbol, period="3mo")
            if hist and hist.closes:
                indicators = TechnicalAnalyzer.calculate(hist.closes, hist.volumes)
                indicators.symbol = quote.symbol
                technical_data[quote.symbol] = indicators

        # 4. Generate the report
        report = report_generator.generate_daily_report(quotes, all_news, technical_data)

        # 5. Optional AI advice
        ai_advice: Optional[str] = None
        if use_ai:
            try:
                ai_model = get_ai_model()
                ai_response = ai_model.generate_daily_advice(
                    market_overview=report["market_overview"],
                    stock_reports=report["sector_reports"],
                    top_news=report_generator.format_report_text(report),
                )
                if ai_response.error:
                    logger.warning("AI daily advice failed: %s", ai_response.error)
                else:
                    ai_advice = ai_response.content
            except Exception as exc:
                logger.warning("AI model unavailable for daily report: %s", exc)

        return DailyReportResponse(
            date=report["date"],
            market_overview=report["market_overview"],
            sector_reports=report["sector_reports"],
            top_news=report["top_news"],
            ai_advice=ai_advice,
        )

    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Failed to generate daily report: %s", exc)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate daily report: {exc}",
        )
