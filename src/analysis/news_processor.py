"""
新闻处理器 - 去重、分类、关联股票
"""
from typing import Optional
from datetime import datetime

from src.data_sources.base import NewsArticle
from src.analysis.sentiment import sentiment_analyzer, SentimentResult
from src.utils.logger import logger


class NewsProcessor:
    """新闻聚合与处理器"""

    def __init__(self):
        self._all_news: list[NewsArticle] = []

    def aggregate_news(
        self,
        finnhub_news: list[NewsArticle] = None,
        rss_news: list[NewsArticle] = None,
        yf_news: list[NewsArticle] = None,
        av_news: list[NewsArticle] = None,
    ) -> list[NewsArticle]:
        """聚合多源新闻并去重"""
        all_news = []
        seen_titles = set()

        for source_news in [finnhub_news, rss_news, yf_news, av_news]:
            if not source_news:
                continue
            for article in source_news:
                title_key = article.title.strip()[:100].lower()
                if title_key in seen_titles:
                    continue
                seen_titles.add(title_key)
                all_news.append(article)

        # 按时间排序
        all_news.sort(key=lambda x: x.published_at, reverse=True)
        self._all_news = all_news
        return all_news

    def analyze_sentiments(self, news: list[NewsArticle] = None) -> list[NewsArticle]:
        """对所有新闻进行情感分析"""
        target = news or self._all_news
        analyzed = []

        for article in target:
            text = f"{article.title} {article.summary}"
            result = sentiment_analyzer.analyze(text)
            article.sentiment_score = result.score
            article.sentiment_label = result.label
            analyzed.append(article)

        return analyzed

    def get_news_for_symbol(self, symbol: str, news: list[NewsArticle] = None) -> list[NewsArticle]:
        """获取与特定股票相关的新闻"""
        target = news or self._all_news
        symbol_upper = symbol.upper()
        return [
            a for a in target
            if symbol_upper in [s.upper() for s in a.symbols]
        ]

    def get_symbol_sentiment(self, symbol: str, news: list[NewsArticle] = None) -> dict:
        """获取特定股票的综合情感评分"""
        related_news = self.get_news_for_symbol(symbol, news)

        if not related_news:
            return {
                "symbol": symbol,
                "avg_score": 0.0,
                "label": "neutral",
                "news_count": 0,
                "positive_count": 0,
                "negative_count": 0,
                "neutral_count": 0,
            }

        scores = [n.sentiment_score for n in related_news if n.sentiment_score != 0]
        avg_score = sum(scores) / len(scores) if scores else 0.0

        positive = sum(1 for n in related_news if n.sentiment_label == "positive")
        negative = sum(1 for n in related_news if n.sentiment_label == "negative")
        neutral = sum(1 for n in related_news if n.sentiment_label == "neutral")

        if avg_score > 0.1:
            label = "positive"
        elif avg_score < -0.1:
            label = "negative"
        else:
            label = "neutral"

        return {
            "symbol": symbol,
            "avg_score": round(avg_score, 4),
            "label": label,
            "news_count": len(related_news),
            "positive_count": positive,
            "negative_count": negative,
            "neutral_count": neutral,
        }

    def get_top_news(self, limit: int = 10) -> list[NewsArticle]:
        """获取最重要的新闻（按情感强度排序）"""
        scored = [n for n in self._all_news if abs(n.sentiment_score) > 0]
        scored.sort(key=lambda x: abs(x.sentiment_score), reverse=True)
        return scored[:limit]

    def get_market_summary(self, news: list[NewsArticle] = None) -> str:
        """生成市场新闻摘要文本"""
        target = news or self._all_news
        if not target:
            return "暂无新闻数据"

        top = target[:20]
        lines = []
        for i, article in enumerate(top, 1):
            sentiment_emoji = {
                "positive": "🟢",
                "negative": "🔴",
                "neutral": "🟡",
            }.get(article.sentiment_label, "⚪")

            symbols_str = ", ".join(article.symbols[:3]) if article.symbols else ""
            symbols_tag = f" [{symbols_str}]" if symbols_str else ""

            lines.append(
                f"{i}. {sentiment_emoji} {article.title}{symbols_tag} "
                f"(来源: {article.source})"
            )

        return "\n".join(lines)


# 全局实例
news_processor = NewsProcessor()
