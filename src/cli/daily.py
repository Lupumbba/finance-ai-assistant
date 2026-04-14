"""
CLI - 每日投资简报命令
"""
import json
from datetime import datetime
from pathlib import Path

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text

from config.settings import settings
from src.data_sources.finnhub_client import FinnhubClient
from src.data_sources.yfinance_client import YFinanceClient
from src.data_sources.rss_aggregator import RSSAggregator
from src.analysis.news_processor import news_processor
from src.analysis.technical import TechnicalAnalyzer
from src.analysis.report_generator import report_generator
from src.ai import get_ai_model
from src.utils.logger import logger

console = Console()


def run_daily_report(use_ai: bool = True, save_to_file: bool = False):
    """执行每日报告生成"""
    console.print("\n[bold cyan]🤖 AI 财经助手 — 正在生成每日投资简报...[/bold cyan]\n")

    # 1. 获取股票行情
    with console.status("[bold green]📡 正在获取股票行情..."):
        symbols = settings.get_all_symbols()
        yf_client = YFinanceClient()
        finnhub = FinnhubClient()

        # 优先使用 yfinance 获取行情（更稳定）
        quotes = yf_client.get_quotes(symbols)

        # 如果 yfinance 失败，尝试 Finnhub
        if not quotes and finnhub.api_key:
            quotes = finnhub.get_quotes(symbols)

        if not quotes:
            console.print("[bold red]❌ 无法获取股票行情数据。请检查网络连接或 API Key 配置。[/bold red]")
            return

    console.print(f"[green]✅ 成功获取 {len(quotes)} 只股票行情[/green]")

    # 2. 获取新闻
    with console.status("[bold green]📰 正在获取市场新闻..."):
        rss = RSSAggregator()
        rss_news = rss.get_all_news(limit=100)

        finnhub_news = []
        if finnhub.api_key:
            finnhub_news = finnhub.get_news(symbols, limit=50)

        # 聚合新闻
        all_news = news_processor.aggregate_news(
            finnhub_news=finnhub_news,
            rss_news=rss_news,
        )

        # 情感分析
        all_news = news_processor.analyze_sentiments(all_news)

    console.print(f"[green]✅ 获取 {len(all_news)} 条新闻并完成情感分析[/green]")

    # 3. 计算技术指标
    with console.status("[bold green]📈 正在计算技术指标..."):
        technical_data = {}
        for quote in quotes:
            hist = yf_client.get_historical(quote.symbol, period="3mo")
            if hist and hist.closes:
                indicators = TechnicalAnalyzer.calculate(hist.closes, hist.volumes)
                indicators.symbol = quote.symbol
                technical_data[quote.symbol] = indicators

    console.print(f"[green]✅ 完成技术指标计算[/green]")

    # 4. 生成报告
    report = report_generator.generate_daily_report(quotes, all_news, technical_data)

    # 5. AI 增强（可选）
    if use_ai:
        with console.status("[bold green]🧠 AI 正在生成投资建议..."):
            try:
                ai_model = get_ai_model()
                ai_response = ai_model.generate_daily_advice(
                    market_overview=report["market_overview"],
                    stock_reports=report["sector_reports"],
                    top_news=report_generator.format_report_text(report),
                )
                if ai_response.error:
                    console.print(f"[yellow]⚠️ AI 分析失败: {ai_response.error}[/yellow]")
                else:
                    report["ai_advice"] = ai_response.content
            except Exception as e:
                console.print(f"[yellow]⚠️ AI 分析不可用: {e}[/yellow]")

    # 6. 渲染输出
    _render_report(report, use_ai)

    # 7. 保存报告
    if save_to_file:
        _save_report(report)


def _render_report(report: dict, use_ai: bool):
    """渲染报告到终端"""
    console.print()
    console.print(Panel(
        Text(report["title"], justify="center", style="bold cyan"),
        style="bold blue",
    ))

    # 市场概览
    overview = report["market_overview"]
    overview_table = Table(show_header=False, box=None, padding=(0, 2))
    overview_table.add_column("指标", style="bold")
    overview_table.add_column("值")
    overview_table.add_row("关注股票", str(overview["total"]))
    overview_table.add_row("上涨/下跌/平盘",
                           f"[green]{overview['gainers']}[/green] / [red]{overview['losers']}[/red] / {overview['neutral']}")
    overview_table.add_row("平均涨跌幅", f"{overview['avg_change']:+.2f}%")
    overview_table.add_row("领涨", f"[green]{overview['top_gainer']}[/green]")
    overview_table.add_row("领跌", f"[red]{overview['top_loser']}[/red]")

    sentiment = report["market_sentiment"]
    sentiment_emoji = {"bullish": "🟢", "bearish": "🔴", "neutral": "🟡"}
    emoji = sentiment_emoji.get(sentiment["label"], "⚪")
    overview_table.add_row("市场情绪", f"{emoji} {sentiment['description']}")

    console.print(Panel(overview_table, title="📈 市场概览", border_style="green"))

    # 各板块行情
    for sector in report["sector_reports"]:
        table = Table(
            title=f"{sector['emoji']} {sector['name']}",
            show_lines=True,
            title_style="bold",
        )
        table.add_column("股票", style="bold cyan", min_width=8)
        table.add_column("价格", justify="right", min_width=10)
        table.add_column("涨跌幅", justify="right", min_width=8)
        table.add_column("情感", justify="center", min_width=8)
        table.add_column("技术面", justify="center", min_width=8)
        table.add_column("AI建议", min_width=12)

        for stock in sector["stocks"]:
            change_color = "green" if stock["change_percent"] > 0 else "red" if stock["change_percent"] < 0 else "white"
            sentiment_emoji = {"positive": "🟢积极", "negative": "🔴消极", "neutral": "🟡中性"}
            tech_signal = {"bullish": "🟢看涨", "bearish": "🔴看跌", "neutral": "🟡中性"}

            table.add_row(
                f"{stock['symbol']}\n{stock['name']}",
                f"${stock['price']:.2f}",
                f"[{change_color}]{stock['change_percent']:+.2f}%[/{change_color}]",
                sentiment_emoji.get(stock["sentiment"]["label"], "⚪未知"),
                tech_signal.get(stock["technical"].get("signal", ""), "⚪无数据"),
                stock["recommendation"]["label"],
            )

        console.print(table)

    # 重点新闻
    console.print(f"\n[bold]📰 今日重点新闻[/bold]")
    for i, news in enumerate(report["top_news"][:10], 1):
        sentiment_emoji = {"positive": "🟢", "negative": "🔴", "neutral": "🟡"}
        emoji = sentiment_emoji.get(news["sentiment_label"], "⚪")
        symbols = ", ".join(news["symbols"][:3]) if news["symbols"] else ""
        symbols_tag = f" [dim][{symbols}][/dim]" if symbols else ""
        console.print(f"  {i}. {emoji} {news['title']}{symbols_tag}")

    # AI 建议
    if use_ai and "ai_advice" in report:
        console.print()
        console.print(Panel(
            report["ai_advice"],
            title="🧠 AI 投资建议",
            border_style="magenta",
        ))

    console.print()
    console.print("[dim]⚠️ 免责声明: 以上分析仅供参考，不构成投资建议[/dim]")


def _save_report(report: dict):
    """保存报告到文件"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"daily_report_{timestamp}.json"
    filepath = settings.reports_dir / filename

    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2, default=str)

    console.print(f"\n[green]📁 报告已保存到: {filepath}[/green]")
