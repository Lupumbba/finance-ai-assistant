"""
Finance AI Assistant - CLI 主入口
"""
import click
from src.utils.logger import logger


@click.group()
@click.version_option(version="1.0.0", prog_name="Finance AI Assistant")
def cli():
    """🤖 AI 财经新闻助手 - 每日投资简报 & 智能问答"""
    pass


@cli.command()
@click.option("--no-ai", is_flag=True, help="不使用 AI 分析，仅展示原始数据")
@click.option("--save", "-s", is_flag=True, help="保存报告到文件")
def daily(no_ai, save):
    """📰 查看每日投资简报"""
    from src.cli.daily import run_daily_report
    run_daily_report(use_ai=not no_ai, save_to_file=save)


@cli.command()
@click.argument("question", required=False)
@click.option("--interactive", "-i", is_flag=True, help="进入交互式问答模式")
def ask(question, interactive):
    """💬 AI 智能问答"""
    from src.cli.ask import run_ask
    run_ask(question=question, interactive=interactive)


@cli.command()
@click.option("--interval", "-n", default=60, help="刷新间隔（秒）", type=int)
@click.option("--symbols", "-s", default=None, help="指定股票代码（逗号分隔）")
def watch(interval, symbols):
    """👁️ 实时行情监控"""
    from src.cli.watch import run_watch
    symbol_list = symbols.split(",") if symbols else None
    run_watch(interval=interval, symbols=symbol_list)


@cli.group()
def portfolio():
    """📊 股票池管理"""
    pass


@portfolio.command("list")
def portfolio_list():
    """查看当前关注的股票"""
    from src.cli.portfolio import list_portfolio
    list_portfolio()


@portfolio.command("add")
@click.argument("symbol")
def portfolio_add(symbol):
    """添加股票到关注列表"""
    from src.cli.portfolio import add_stock
    add_stock(symbol.upper())


@portfolio.command("remove")
@click.argument("symbol")
def portfolio_remove(symbol):
    """从关注列表移除股票"""
    from src.cli.portfolio import remove_stock
    remove_stock(symbol.upper())


if __name__ == "__main__":
    cli()
