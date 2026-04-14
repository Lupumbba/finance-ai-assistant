"""
基础测试 - 验证核心模块可正常导入和初始化
"""
import sys
from pathlib import Path

# 添加项目根目录到 path
sys.path.insert(0, str(Path(__file__).parent.parent))


def test_config():
    """测试配置模块"""
    from config.settings import settings
    assert settings.project_root.exists()
    assert len(settings.get_all_symbols()) > 0
    print(f"✅ 配置模块正常 - 股票池: {len(settings.get_all_symbols())} 只")


def test_data_models():
    """测试数据模型"""
    from src.data_sources.base import StockQuote, NewsArticle, HistoricalData

    quote = StockQuote(symbol="AAPL", price=180.0, change=2.5, change_percent=1.4)
    assert quote.symbol == "AAPL"
    assert quote.to_dict()["symbol"] == "AAPL"

    news = NewsArticle(title="Test News", source="Test")
    assert news.title == "Test News"

    print("✅ 数据模型正常")


def test_yfinance_client():
    """测试 yfinance 客户端"""
    from src.data_sources.yfinance_client import YFinanceClient
    client = YFinanceClient()
    assert client is not None
    print("✅ YFinance 客户端初始化正常")


def test_finnhub_client():
    """测试 Finnhub 客户端"""
    from src.data_sources.finnhub_client import FinnhubClient
    client = FinnhubClient()
    assert client is not None
    print("✅ Finnhub 客户端初始化正常")


def test_rss_aggregator():
    """测试 RSS 聚合器"""
    from src.data_sources.rss_aggregator import RSSAggregator
    aggregator = RSSAggregator()
    assert aggregator is not None
    print("✅ RSS 聚合器初始化正常")


def test_sentiment_analyzer():
    """测试情感分析"""
    from src.analysis.sentiment import sentiment_analyzer

    result = sentiment_analyzer.analyze("Apple stock surges to new highs")
    assert result.label in ("positive", "negative", "neutral")
    assert -1.0 <= result.score <= 1.0

    result2 = sentiment_analyzer.analyze("Stock crashes amid fears")
    assert result2.label in ("positive", "negative", "neutral")

    print(f"✅ 情感分析正常 - '上涨'={result.label}, '下跌'={result2.label}")


def test_technical_analyzer():
    """测试技术指标计算"""
    from src.analysis.technical import TechnicalAnalyzer

    # 生成模拟数据
    closes = [100 + i * 0.5 + (i % 5) * 2 for i in range(100)]
    volumes = [1000000 + i * 10000 for i in range(100)]

    indicators = TechnicalAnalyzer.calculate(closes, volumes)
    assert 0 <= indicators.rsi <= 100
    assert indicators.signal in ("bullish", "bearish", "neutral")
    assert indicators.sma_20 > 0

    print(f"✅ 技术指标正常 - RSI={indicators.rsi}, 信号={indicators.signal}")


def test_news_processor():
    """测试新闻处理器"""
    from src.analysis.news_processor import NewsProcessor
    from src.data_sources.base import NewsArticle

    processor = NewsProcessor()
    news = [
        NewsArticle(title="Apple announces new iPhone", symbols=["AAPL"]),
        NewsArticle(title="Apple announces new iPhone", symbols=["AAPL"]),  # 重复
        NewsArticle(title="Microsoft earnings beat expectations", symbols=["MSFT"]),
    ]

    aggregated = processor.aggregate_news(rss_news=news)
    assert len(aggregated) == 2  # 去重后

    print("✅ 新闻处理器正常")


def test_report_generator():
    """测试报告生成器"""
    from src.analysis.report_generator import ReportGenerator
    from src.data_sources.base import StockQuote

    generator = ReportGenerator()
    assert generator is not None
    print("✅ 报告生成器初始化正常")


def test_ai_factory():
    """测试 AI 模型工厂"""
    from src.ai import get_ai_model

    model = get_ai_model()
    assert model is not None
    print(f"✅ AI 模型工厂正常 - 当前: {model.provider_name}/{model.model_name}")


def test_cache():
    """测试缓存模块"""
    from src.utils.cache import CacheManager
    import tempfile
    import os

    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name

    try:
        cache = CacheManager(db_path)
        cache.set("test_key", {"value": 123}, ttl=60)
        result = cache.get("test_key")
        assert result == {"value": 123}
        cache.delete("test_key")
        assert cache.get("test_key") is None
        print("✅ 缓存模块正常")
    finally:
        os.unlink(db_path)


if __name__ == "__main__":
    print("=" * 50)
    print("🧪 Finance AI Assistant - 单元测试")
    print("=" * 50)
    print()

    tests = [
        test_config,
        test_data_models,
        test_yfinance_client,
        test_finnhub_client,
        test_rss_aggregator,
        test_sentiment_analyzer,
        test_technical_analyzer,
        test_news_processor,
        test_report_generator,
        test_ai_factory,
        test_cache,
    ]

    passed = 0
    failed = 0
    for test in tests:
        try:
            test()
            passed += 1
        except Exception as e:
            print(f"❌ {test.__name__} 失败: {e}")
            failed += 1

    print()
    print("=" * 50)
    print(f"结果: {passed} 通过, {failed} 失败")
    print("=" * 50)
