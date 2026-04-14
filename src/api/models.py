"""
Pydantic request/response models for the Finance AI Assistant API.
"""
from typing import Optional
from pydantic import BaseModel, Field


# ---- AI Q&A ----

class AskRequest(BaseModel):
    """Request body for POST /api/ask"""
    question: str = Field(..., min_length=1, description="The user's financial question")


class AskResponse(BaseModel):
    """Response for POST /api/ask"""
    answer: str
    model: str
    provider: str


# ---- Stock ----

class StockInfo(BaseModel):
    """Detailed stock information with enriched fields"""
    symbol: str
    name: str = ""
    price: float = 0.0
    change: float = 0.0
    change_percent: float = 0.0
    volume: int = 0
    market_cap: float = 0.0
    pe_ratio: float = 0.0
    sentiment: Optional[dict] = None
    technical_signal: str = "neutral"
    recommendation: Optional[dict] = None


# ---- News ----

class NewsItem(BaseModel):
    """A single news article"""
    title: str
    source: str = ""
    url: str = ""
    published_at: str = ""
    sentiment_label: str = ""
    symbols: list[str] = Field(default_factory=list)


# ---- Daily Report ----

class DailyReportResponse(BaseModel):
    """Response for GET /api/daily"""
    date: str
    market_overview: dict
    sector_reports: list[dict]
    top_news: list[dict]
    ai_advice: Optional[str] = None
