"""
Finance AI Assistant - 全局配置管理
"""
import os
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
import yaml


class Settings:
    """全局配置管理器"""

    def __init__(self):
        # 项目根目录
        self.project_root = Path(__file__).parent.parent
        self.data_dir = self.project_root / "data"
        self.config_dir = self.project_root / "config"
        self.reports_dir = self.data_dir / "reports"

        # 确保目录存在
        self.data_dir.mkdir(exist_ok=True)
        self.reports_dir.mkdir(exist_ok=True)

        # 加载 .env
        load_dotenv(self.project_root / ".env")

        # 加载 YAML 配置
        self.stocks_config = self._load_yaml("stocks.yaml")
        self.news_config = self._load_yaml("news_sources.yaml")

    def _load_yaml(self, filename: str) -> dict:
        """加载 YAML 配置文件"""
        filepath = self.config_dir / filename
        if filepath.exists():
            with open(filepath, "r", encoding="utf-8") as f:
                return yaml.safe_load(f) or {}
        return {}

    # ---- 数据源配置 ----
    @property
    def finnhub_api_key(self) -> str:
        return os.getenv("FINNHUB_API_KEY", "")

    @property
    def alpha_vantage_api_key(self) -> str:
        return os.getenv("ALPHA_VANTAGE_API_KEY", "")

    # ---- AI 模型配置 ----
    @property
    def ai_provider(self) -> str:
        return os.getenv("AI_PROVIDER", "openai").lower()

    @property
    def openai_api_key(self) -> str:
        return os.getenv("OPENAI_API_KEY", "")

    @property
    def openai_base_url(self) -> str:
        return os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")

    @property
    def openai_model(self) -> str:
        return os.getenv("OPENAI_MODEL", "gpt-4o-mini")

    @property
    def claude_api_key(self) -> str:
        return os.getenv("CLAUDE_API_KEY", "")

    @property
    def claude_model(self) -> str:
        return os.getenv("CLAUDE_MODEL", "claude-3-haiku-20240307")

    @property
    def deepseek_api_key(self) -> str:
        return os.getenv("DEEPSEEK_API_KEY", "")

    @property
    def deepseek_base_url(self) -> str:
        return os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1")

    @property
    def deepseek_model(self) -> str:
        return os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

    @property
    def doubao_api_key(self) -> str:
        return os.getenv("DOUBAO_API_KEY", "")

    @property
    def doubao_model(self) -> str:
        return os.getenv("DOUBAO_MODEL", "doubao-pro-32k")

    @property
    def ollama_base_url(self) -> str:
        return os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")

    @property
    def ollama_model(self) -> str:
        return os.getenv("OLLAMA_MODEL", "qwen2.5:7b")

    # ---- 缓存配置 ----
    @property
    def cache_expire_news(self) -> int:
        return int(os.getenv("CACHE_EXPIRE_NEWS", "3600"))

    @property
    def cache_expire_quotes(self) -> int:
        return int(os.getenv("CACHE_EXPIRE_QUOTES", "300"))

    @property
    def cache_expire_analysis(self) -> int:
        return int(os.getenv("CACHE_EXPIRE_ANALYSIS", "3600"))

    # ---- 应用配置 ----
    @property
    def log_level(self) -> str:
        return os.getenv("LOG_LEVEL", "INFO")

    @property
    def web_port(self) -> int:
        return int(os.getenv("WEB_PORT", "8501"))

    @property
    def api_port(self) -> int:
        return int(os.getenv("API_PORT", "8000"))

    # ---- 股票池 ----
    def get_all_symbols(self) -> list[str]:
        """获取所有关注的股票代码"""
        symbols = []
        for sector_data in self.stocks_config.get("sectors", {}).values():
            for stock in sector_data.get("stocks", []):
                symbols.append(stock["symbol"])
        return symbols

    def get_symbols_by_sector(self) -> dict[str, list[dict]]:
        """按板块获取股票列表"""
        result = {}
        for sector_key, sector_data in self.stocks_config.get("sectors", {}).items():
            result[sector_key] = {
                "name": sector_data.get("name", ""),
                "emoji": sector_data.get("emoji", ""),
                "stocks": sector_data.get("stocks", []),
            }
        return result

    def get_stock_name(self, symbol: str) -> str:
        """根据代码获取股票名称"""
        for sector_data in self.stocks_config.get("sectors", {}).values():
            for stock in sector_data.get("stocks", []):
                if stock["symbol"] == symbol.upper():
                    return stock["name"]
        return symbol


# 全局单例
settings = Settings()
