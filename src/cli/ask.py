"""
CLI - AI 智能问答命令
"""
import re

from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown

from config.settings import settings
from src.data_sources.yfinance_client import YFinanceClient
from src.data_sources.finnhub_client import FinnhubClient
from src.data_sources.rss_aggregator import RSSAggregator
from src.analysis.news_processor import news_processor
from src.analysis.technical import TechnicalAnalyzer
from src.ai import get_ai_model
from src.utils.logger import logger

console = Console()


def run_ask(question: str = None, interactive: bool = False):
    """执行 AI 问答"""
    if interactive or not question:
        _interactive_mode()
    else:
        _single_question(question)


def _extract_symbols(text: str) -> list[str]:
    """从文本中提取股票代码"""
    all_symbols = settings.get_all_symbols()
    found = []

    # 匹配 $SYMBOL 或大写代码
    patterns = re.findall(r'\$?([A-Z]{2,5})\b', text)
    for code in patterns:
        if code in all_symbols and code not in found:
            found.append(code)

    # 匹配常见公司名称
    name_map = {
        "苹果": "AAPL", "微软": "MSFT", "英伟达": "NVDA", "谷歌": "GOOGL",
        "亚马逊": "AMZN", "meta": "META", "特斯拉": "TSLA", "谷歌": "GOOGL",
        "甲骨文": "ORCL", "奈飞": "NFLX", "网飞": "NFLX",
        "摩根": "JPM", "高盛": "GS", "visa": "V", "万事达": "MA",
        "可口可乐": "KO", "百事": "PEP", "沃尔玛": "WMT", "麦当劳": "MCD",
        "迪士尼": "DIS", "uber": "UBER",
    }
    text_lower = text.lower()
    for name, symbol in name_map.items():
        if name in text_lower and symbol not in found:
            found.append(symbol)

    return found


def _get_stock_context(symbols: list[str]) -> dict:
    """获取股票上下文数据"""
    context = {}
    yf_client = YFinanceClient()

    for symbol in symbols:
        quote = yf_client.get_quote(symbol)
        if quote:
            hist = yf_client.get_historical(symbol, period="3mo")
            tech = None
            if hist and hist.closes:
                tech = TechnicalAnalyzer.calculate(hist.closes, hist.volumes)
                tech.symbol = symbol

            related_news = news_processor.get_news_for_symbol(symbol)
            sentiment = news_processor.get_symbol_sentiment(symbol)

            context[symbol] = {
                "quote": quote.to_dict(),
                "technical": tech.to_dict() if tech else {},
                "sentiment": sentiment,
                "recent_news": [n.to_dict() for n in related_news[:5]],
            }

    return context


def _single_question(question: str):
    """回答单个问题"""
    console.print(f"\n[bold cyan]🤖 正在分析您的问题...[/bold cyan]\n")

    # 提取相关股票
    symbols = _extract_symbols(question)

    # 获取数据
    stock_context = {}
    if symbols:
        with console.status(f"[bold green]📡 正在获取 {', '.join(symbols)} 的数据..."):
            stock_context = _get_stock_context(symbols)

    # 获取最新新闻
    with console.status("[bold green]📰 正在获取最新新闻..."):
        rss = RSSAggregator()
        rss_news = rss.get_all_news(limit=30)
        all_news = news_processor.aggregate_news(rss_news=rss_news)
        all_news = news_processor.analyze_sentiments(all_news)
        news_summary = news_processor.get_market_summary(all_news)

    # AI 分析
    with console.status("[bold green]🧠 AI 正在思考..."):
        try:
            ai_model = get_ai_model()
            response = ai_model.analyze_stock(
                question=question,
                stock_data=stock_context if stock_context else "无特定股票数据",
                news_summary=news_summary,
            )
        except Exception as e:
            console.print(f"[bold red]❌ AI 分析失败: {e}[/bold red]")
            return

    # 渲染结果
    if response.error:
        console.print(f"[bold red]❌ {response.error}[/bold red]")
    else:
        console.print(Panel(
            Markdown(response.content),
            title=f"🤖 AI 分析结果 (模型: {response.provider}/{response.model})",
            border_style="cyan",
        ))

    console.print()


def _interactive_mode():
    """交互式问答模式"""
    console.print("\n[bold cyan]🤖 AI 财经助手 — 交互式问答模式[/bold cyan]")
    console.print("[dim]输入问题进行提问，输入 'quit' 或 'exit' 退出[/dim]\n")

    # 预加载新闻
    with console.status("[bold green]📰 正在加载最新新闻..."):
        rss = RSSAggregator()
        rss_news = rss.get_all_news(limit=50)
        all_news = news_processor.aggregate_news(rss_news=rss_news)
        all_news = news_processor.analyze_sentiments(all_news)

    console.print("[green]✅ 新闻数据已加载[/green]\n")

    while True:
        try:
            question = console.input("[bold cyan]💬 您的问题> [/bold cyan]").strip()

            if not question:
                continue
            if question.lower() in ("quit", "exit", "q"):
                console.print("[dim]👋 再见！[/dim]\n")
                break

            # 提取股票并获取数据
            symbols = _extract_symbols(question)
            stock_context = {}
            if symbols:
                stock_context = _get_stock_context(symbols)

            news_summary = news_processor.get_market_summary(all_news)

            # AI 分析
            try:
                ai_model = get_ai_model()
                response = ai_model.analyze_stock(
                    question=question,
                    stock_data=stock_context if stock_context else "无特定股票数据",
                    news_summary=news_summary,
                )
            except Exception as e:
                console.print(f"[red]❌ AI 分析失败: {e}[/red]\n")
                continue

            if response.error:
                console.print(f"[red]❌ {response.error}[/red]\n")
            else:
                console.print(Panel(
                    Markdown(response.content),
                    title="🤖 AI 回答",
                    border_style="cyan",
                ))
                console.print()

        except KeyboardInterrupt:
            console.print("\n[dim]👋 再见！[/dim]\n")
            break
        except EOFError:
            break
