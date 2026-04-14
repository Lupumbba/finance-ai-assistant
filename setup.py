[build-system]
requires = ["setuptools>=68.0", "wheel"]
build-backend = "setuptools.backends._legacy:_Backend"

[project]
name = "finance-ai-assistant"
version = "1.0.0"
description = "AI 财经新闻助手 - 每日投资简报 & 智能问答"
readme = "README.md"
requires-python = ">=3.10"
license = {text = "MIT"}

dependencies = [
    "click>=8.1.0",
    "rich>=13.0.0",
    "python-dotenv>=1.0.0",
    "pyyaml>=6.0",
    "finnhub-python>=2.4.0",
    "yfinance>=0.2.31",
    "feedparser>=6.0.0",
    "requests>=2.31.0",
    "pandas>=2.2.0",
    "numpy>=1.26.0",
    "openai>=1.12.0",
    "anthropic>=0.18.0",
    "httpx>=0.27.0",
    "fastapi>=0.110.0",
    "uvicorn>=0.27.0",
    "pydantic>=2.6.0",
    "streamlit>=1.31.0",
    "plotly>=5.19.0",
]

[project.scripts]
finance = "src.cli.main:cli"

[tool.setuptools.packages.find]
include = ["src*", "config*"]
