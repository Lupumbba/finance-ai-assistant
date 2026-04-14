"""
Real-time watch endpoint -- GET /api/watch (Server-Sent Events)

Streams stock price updates to the client every 30 seconds.
"""
import asyncio
import json
from datetime import datetime

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from src.data_sources.yfinance_client import YFinanceClient
from src.data_sources.finnhub_client import FinnhubClient
from config.settings import settings
from src.utils.logger import logger

router = APIRouter(prefix="/api", tags=["watch"])

# Streaming interval in seconds
STREAM_INTERVAL = 30


async def _generate_stock_stream():
    """
    Async generator that yields SSE-formatted stock price updates.

    Each event is a JSON object with a ``data`` field containing
    a list of stock quotes, sent every ``STREAM_INTERVAL`` seconds.
    """
    yf_client = YFinanceClient()
    finnhub = FinnhubClient()
    symbols = settings.get_all_symbols()

    try:
        while True:
            try:
                quotes = yf_client.get_quotes(symbols)
                if not quotes and finnhub.api_key:
                    quotes = finnhub.get_quotes(symbols)

                payload = {
                    "timestamp": datetime.now().isoformat(),
                    "stocks": [
                        q.to_dict() for q in quotes
                    ] if quotes else [],
                }

                # SSE format: "data: <json>\n\n"
                yield f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"

            except Exception as exc:
                logger.error("Error during watch stream update: %s", exc)
                error_payload = {
                    "timestamp": datetime.now().isoformat(),
                    "error": str(exc),
                    "stocks": [],
                }
                yield f"data: {json.dumps(error_payload, ensure_ascii=False)}\n\n"

            await asyncio.sleep(STREAM_INTERVAL)

    except asyncio.CancelledError:
        # Client disconnected
        logger.info("Watch SSE stream closed by client")
        return


@router.get("/watch")
async def watch_stocks():
    """
    Server-Sent Events endpoint for real-time stock price updates.

    Connect with an EventSource client.  The server pushes a JSON
    payload containing current quotes for all tracked stocks every
    30 seconds.

    Example payload::

        {
            "timestamp": "2025-01-15T10:30:00",
            "stocks": [
                {
                    "symbol": "AAPL",
                    "name": "Apple Inc.",
                    "price": 198.50,
                    "change": 1.23,
                    "change_percent": 0.62,
                    ...
                }
            ]
        }
    """
    try:
        symbols = settings.get_all_symbols()
        if not symbols:
            raise HTTPException(
                status_code=503,
                detail="No tracked symbols configured. "
                       "Check stocks.yaml configuration.",
            )

        return StreamingResponse(
            _generate_stock_stream(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",  # Disable nginx buffering
            },
        )

    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Failed to start watch stream: %s", exc)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to start watch stream: {exc}",
        )
