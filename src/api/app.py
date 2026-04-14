"""
FastAPI application factory for Finance AI Assistant.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.routes import daily, ask, news, stocks, watch


def create_app() -> FastAPI:
    """
    Create and configure the FastAPI application.

    Returns:
        Configured FastAPI instance.
    """
    app = FastAPI(
        title="Finance AI Assistant API",
        description="Backend API for the Finance AI Assistant project. "
                    "Provides stock quotes, news, technical analysis, "
                    "daily reports, and AI-powered Q&A.",
        version="1.0.0",
    )

    # CORS middleware -- allow all origins for development
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Include route modules
    app.include_router(daily.router)
    app.include_router(ask.router)
    app.include_router(news.router)
    app.include_router(stocks.router)
    app.include_router(watch.router)

    @app.get("/", tags=["health"])
    async def health_check():
        """Health check endpoint."""
        return {"status": "ok", "service": "Finance AI Assistant API"}

    return app


# Module-level app instance for `uvicorn src.api.app:app`
app = create_app()
