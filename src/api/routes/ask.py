"""
AI Q&A endpoint -- POST /api/ask
"""
import re

from fastapi import APIRouter, HTTPException

from src.api.models import AskRequest, AskResponse
from src.data_sources.yfinance_client import YFinanceClient
from src.data_sources.finnhub_client import FinnhubClient
from src.data_sources.rss_aggregator import RSSAggregator
from src.analysis.news_processor import news_processor
from src.analysis.technical import TechnicalAnalyzer
from src.ai import get_ai_model
from config.settings import settings
from src.utils.logger import logger

router = APIRouter(prefix="/api", tags=["ask"])


def _extract_symbols(text: str) -> list[str]:
    """
    Extract stock symbols from user question text.

    Matches patterns like $AAPL, AAPL, and known company names.
    """
    symbols = set()
    text_upper = text.upper()

    # Direct ticker patterns: $AAPL or standalone 2-5 uppercase letters
    code_pattern = re.findall(r'\$?([A-Z]{2,5})\b', text_upper)
    all_symbols = settings.get_all_symbols()
    for code in code_pattern:
        if code in all_symbols:
            symbols.add(code)

    # Match known company names from RSS aggregator mapping
    from src.data_sources.rss_aggregator import RSSAggregator
    for name, symbol in RSSAggregator.COMPANY_MAP.items():
        if name in text.lower():
            symbols.add(symbol)

    return list(symbols)


@router.post("/ask", response_model=AskResponse)
async def ask_question(request: AskRequest):
    """
    Ask a finance-related question and get an AI-powered answer.

    The endpoint extracts stock symbols from the question, fetches
    relevant market data and news, then forwards everything to the
    configured AI model for analysis.
    """
    try:
        # 1. Extract symbols from the question
        symbols = _extract_symbols(request.question)

        # 2. Fetch stock data for detected symbols
        stock_data: dict = {}
        technical_data: dict = {}
        yf_client = YFinanceClient()

        if symbols:
            quotes = yf_client.get_quotes(symbols)
            for quote in quotes:
                stock_data[quote.symbol] = quote.to_dict()

                hist = yf_client.get_historical(quote.symbol, period="3mo")
                if hist and hist.closes:
                    indicators = TechnicalAnalyzer.calculate(hist.closes, hist.volumes)
                    indicators.symbol = quote.symbol
                    technical_data[quote.symbol] = indicators.to_dict()

        # 3. Fetch related news
        news_summary = ""
        if symbols:
            rss = RSSAggregator()
            related = rss.get_news_by_symbols(symbols, limit=20)
            if related:
                lines = []
                for article in related[:10]:
                    lines.append(
                        f"- [{article.sentiment_label}] {article.title} "
                        f"(source: {article.source})"
                    )
                news_summary = "\n".join(lines)

        # 4. Call the AI model
        ai_model = get_ai_model()
        ai_response = ai_model.analyze_stock(
            question=request.question,
            stock_data=stock_data,
            news_summary=news_summary or "No related news found.",
            technical_data=technical_data or None,
        )

        if ai_response.error:
            raise HTTPException(
                status_code=502,
                detail=f"AI model returned an error: {ai_response.error}",
            )

        return AskResponse(
            answer=ai_response.content,
            model=ai_response.model,
            provider=ai_response.provider,
        )

    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Ask endpoint failed: %s", exc)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to process question: {exc}",
        )
