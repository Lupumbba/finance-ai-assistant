"""
每日投资报告生成器
"""
from typing import Optional
from datetime import datetime

from config.settings import settings
from src.data_sources.base import StockQuote, NewsArticle
from src.analysis.technical import TechnicalAnalyzer, TechnicalIndicators
from src.analysis.news_processor import news_processor
from src.utils.logger import logger


class ReportGenerator:
    """每日投资简报生成器"""

    def __init__(self):
        self.date = datetime.now().strftime("%Y-%m-%d")

    def generate_daily_report(
        self,
        quotes: list[StockQuote],
        news: list[NewsArticle],
        technical_data: dict[str, TechnicalIndicators],
    ) -> dict:
        """生成完整的每日投资简报"""
        sectors = settings.get_symbols_by_sector()

        report = {
            "date": self.date,
            "title": f"📊 AI 财经助手 — 每日投资简报 ({self.date})",
            "market_overview": self._generate_market_overview(quotes),
            "sector_reports": [],
            "top_news": self._get_top_news(news),
            "market_sentiment": self._calculate_market_sentiment(quotes, news),
        }

        # 按板块生成报告
        for sector_key, sector_info in sectors.items():
            sector_symbols = [s["symbol"] for s in sector_info["stocks"]]
            sector_quotes = [q for q in quotes if q.symbol in sector_symbols]

            if not sector_quotes:
                continue

            sector_report = {
                "name": sector_info["name"],
                "emoji": sector_info["emoji"],
                "stocks": [],
            }

            for quote in sector_quotes:
                symbol = quote.symbol
                stock_report = self._generate_stock_report(
                    quote=quote,
                    news=news,
                    technical=technical_data.get(symbol),
                )
                sector_report["stocks"].append(stock_report)

            # 板块排序：按涨跌幅
            sector_report["stocks"].sort(
                key=lambda x: x.get("change_percent", 0), reverse=True
            )
            report["sector_reports"].append(sector_report)

        return report

    def _generate_market_overview(self, quotes: list[StockQuote]) -> dict:
        """生成市场概览"""
        if not quotes:
            return {"total": 0, "gainers": 0, "losers": 0, "neutral": 0}

        gainers = sum(1 for q in quotes if q.change_percent > 0)
        losers = sum(1 for q in quotes if q.change_percent < 0)
        neutral = sum(1 for q in quotes if q.change_percent == 0)

        avg_change = sum(q.change_percent for q in quotes) / len(quotes)

        return {
            "total": len(quotes),
            "gainers": gainers,
            "losers": losers,
            "neutral": neutral,
            "avg_change": round(avg_change, 2),
            "top_gainer": max(quotes, key=lambda x: x.change_percent).symbol if quotes else "",
            "top_loser": min(quotes, key=lambda x: x.change_percent).symbol if quotes else "",
        }

    def _generate_stock_report(
        self,
        quote: StockQuote,
        news: list[NewsArticle],
        technical: Optional[TechnicalIndicators],
    ) -> dict:
        """生成单只股票报告"""
        symbol = quote.symbol

        # 获取相关新闻
        related_news = news_processor.get_news_for_symbol(symbol, news)
        sentiment = news_processor.get_symbol_sentiment(symbol, news)

        # 技术指标
        tech_dict = technical.to_dict() if technical else {}

        # 综合建议
        recommendation = self._generate_recommendation(
            quote, sentiment, technical
        )

        return {
            "symbol": symbol,
            "name": quote.name,
            "price": quote.price,
            "change": quote.change,
            "change_percent": quote.change_percent,
            "volume": quote.volume,
            "market_cap": quote.market_cap,
            "pe_ratio": quote.pe_ratio,
            "sentiment": sentiment,
            "technical": tech_dict,
            "related_news": [n.to_dict() for n in related_news[:5]],
            "recommendation": recommendation,
        }

    def _generate_recommendation(
        self,
        quote: StockQuote,
        sentiment: dict,
        technical: Optional[TechnicalIndicators],
    ) -> dict:
        """生成投资建议"""
        score = 0
        reasons = []

        # 价格动量
        if quote.change_percent > 2:
            score += 1
            reasons.append(f"今日涨幅 {quote.change_percent}%，动能强劲")
        elif quote.change_percent < -2:
            score -= 1
            reasons.append(f"今日跌幅 {quote.change_percent}%，短期承压")

        # 情感分析
        if sentiment.get("label") == "positive":
            score += 1
            reasons.append(f"新闻情感积极 (正面 {sentiment.get('positive_count', 0)} 条)")
        elif sentiment.get("label") == "negative":
            score -= 1
            reasons.append(f"新闻情感消极 (负面 {sentiment.get('negative_count', 0)} 条)")

        # 技术指标
        if technical:
            if technical.signal == "bullish":
                score += 1
                reasons.append("技术面看涨信号")
            elif technical.signal == "bearish":
                score -= 1
                reasons.append("技术面看跌信号")

            if technical.rsi < 30:
                score += 1
                reasons.append(f"RSI={technical.rsi}，超卖区域，可能反弹")
            elif technical.rsi > 70:
                score -= 1
                reasons.append(f"RSI={technical.rsi}，超买区域，注意回调")

        # 综合判断
        if score >= 2:
            label = "看涨 🟢"
            action = "建议关注买入机会"
        elif score >= 1:
            label = "偏多 🟢"
            action = "可适当关注"
        elif score <= -2:
            label = "看跌 🔴"
            action = "建议谨慎，考虑减仓"
        elif score <= -1:
            label = "偏空 🔴"
            action = "建议观望"
        else:
            label = "中性 🟡"
            action = "暂无明显方向，建议持有观望"

        return {
            "label": label,
            "action": action,
            "score": score,
            "reasons": reasons,
        }

    def _get_top_news(self, news: list[NewsArticle], limit: int = 10) -> list[dict]:
        """获取今日重点新闻"""
        top = news[:limit]
        return [
            {
                "title": n.title,
                "source": n.source,
                "symbols": n.symbols,
                "sentiment_label": n.sentiment_label,
                "sentiment_score": n.sentiment_score,
                "url": n.url,
            }
            for n in top
        ]

    def _calculate_market_sentiment(
        self, quotes: list[StockQuote], news: list[NewsArticle]
    ) -> dict:
        """计算市场整体情绪"""
        if not quotes:
            return {"label": "neutral", "description": "数据不足"}

        avg_change = sum(q.change_percent for q in quotes) / len(quotes)
        positive_news = sum(1 for n in news if n.sentiment_label == "positive")
        negative_news = sum(1 for n in news if n.sentiment_label == "negative")
        total_news = len([n for n in news if n.sentiment_label])

        if avg_change > 0.5 and positive_news > negative_news:
            label = "bullish"
            description = "市场整体偏乐观"
        elif avg_change < -0.5 and negative_news > positive_news:
            label = "bearish"
            description = "市场整体偏悲观"
        else:
            label = "neutral"
            description = "市场情绪中性"

        return {
            "label": label,
            "description": description,
            "avg_change": round(avg_change, 2),
            "positive_news": positive_news,
            "negative_news": negative_news,
            "total_analyzed": total_news,
        }

    def format_report_text(self, report: dict) -> str:
        """将报告格式化为纯文本"""
        lines = []
        lines.append("=" * 60)
        lines.append(report["title"])
        lines.append("=" * 60)
        lines.append("")

        # 市场概览
        overview = report["market_overview"]
        lines.append(f"📈 市场概览:")
        lines.append(f"   关注股票: {overview['total']} 只")
        lines.append(f"   上涨: {overview['gainers']} | 下跌: {overview['losers']} | 平盘: {overview['neutral']}")
        lines.append(f"   平均涨跌: {overview['avg_change']}%")
        lines.append(f"   领涨: {overview['top_gainer']} | 领跌: {overview['top_loser']}")
        lines.append("")

        # 市场情绪
        sentiment = report["market_sentiment"]
        sentiment_emoji = {"bullish": "🟢", "bearish": "🔴", "neutral": "🟡"}
        emoji = sentiment_emoji.get(sentiment["label"], "⚪")
        lines.append(f"{emoji} 市场情绪: {sentiment['description']}")
        lines.append("")

        # 各板块
        for sector in report["sector_reports"]:
            lines.append(f"{sector['emoji']} {sector['name']}")
            lines.append("-" * 40)

            for stock in sector["stocks"]:
                change_emoji = "📈" if stock["change_percent"] > 0 else "📉" if stock["change_percent"] < 0 else "➡️"
                lines.append(
                    f"  {change_emoji} {stock['symbol']} ({stock['name']}) "
                    f"${stock['price']:.2f} ({stock['change_percent']:+.2f}%) "
                    f"| 情感: {stock['sentiment']['label']} "
                    f"| 建议: {stock['recommendation']['label']}"
                )

            lines.append("")

        # 重点新闻
        lines.append("📰 今日重点新闻:")
        lines.append("-" * 40)
        for i, news in enumerate(report["top_news"], 1):
            symbols = ", ".join(news["symbols"][:3]) if news["symbols"] else ""
            sentiment_emoji = {"positive": "🟢", "negative": "🔴", "neutral": "🟡"}
            emoji = sentiment_emoji.get(news["sentiment_label"], "⚪")
            lines.append(f"  {i}. {emoji} {news['title']}")
            if symbols:
                lines.append(f"     相关: {symbols} | 来源: {news['source']}")

        lines.append("")
        lines.append("=" * 60)
        lines.append("⚠️ 免责声明: 以上分析仅供参考，不构成投资建议")
        lines.append("=" * 60)

        return "\n".join(lines)


# 全局实例
report_generator = ReportGenerator()
