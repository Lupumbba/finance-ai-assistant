"""
CLI - 实时行情监控
"""
import time

from rich.console import Console
from rich.table import Table
from rich.live import Live

from config.settings import settings
from src.data_sources.yfinance_client import YFinanceClient
from src.utils.logger import logger

console = Console()


def run_watch(interval: int = 60, symbols: list[str] = None):
    """实时行情监控"""
    target_symbols = symbols or settings.get_all_symbols()

    console.print(f"\n[bold cyan]👁️ 实时行情监控[/bold cyan]")
    console.print(f"[dim]每 {interval} 秒刷新一次 | 监控 {len(target_symbols)} 只股票[/dim]")
    console.print("[dim]按 Ctrl+C 退出[/dim]\n")

    yf_client = YFinanceClient()

    try:
        with Live(console=console, refresh_per_second=1) as live:
            while True:
                quotes = yf_client.get_quotes(target_symbols)
                if not quotes:
                    console.print("[red]❌ 无法获取行情数据[/red]")
                    time.sleep(interval)
                    continue

                table = _build_table(quotes)
                live.update(table)

                time.sleep(interval)

    except KeyboardInterrupt:
        console.print("\n[dim]👋 监控已停止[/dim]\n")


def _build_table(quotes: list) -> Table:
    """构建行情表格"""
    table = Table(
        title=f"📊 实时行情 ({time.strftime('%H:%M:%S')})",
        show_lines=True,
        title_style="bold",
    )
    table.add_column("股票", style="bold cyan", min_width=10)
    table.add_column("价格", justify="right", min_width=10)
    table.add_column("涨跌额", justify="right", min_width=10)
    table.add_column("涨跌幅", justify="right", min_width=10)
    table.add_column("成交量", justify="right", min_width=12)
    table.add_column("市值", justify="right", min_width=14)

    for q in sorted(quotes, key=lambda x: abs(x.change_percent), reverse=True):
        change_color = "green" if q.change_percent > 0 else "red" if q.change_percent < 0 else "white"
        arrow = "↑" if q.change_percent > 0 else "↓" if q.change_percent < 0 else "→"

        # 格式化市值
        if q.market_cap >= 1e12:
            market_cap_str = f"${q.market_cap/1e12:.1f}T"
        elif q.market_cap >= 1e9:
            market_cap_str = f"${q.market_cap/1e9:.1f}B"
        elif q.market_cap >= 1e6:
            market_cap_str = f"${q.market_cap/1e6:.1f}M"
        else:
            market_cap_str = f"${q.market_cap:,.0f}"

        # 格式化成交量
        if q.volume >= 1e6:
            vol_str = f"{q.volume/1e6:.1f}M"
        elif q.volume >= 1e3:
            vol_str = f"{q.volume/1e3:.1f}K"
        else:
            vol_str = f"{q.volume:,.0f}"

        table.add_row(
            f"{q.symbol}\n[dim]{q.name}[/dim]",
            f"${q.price:.2f}",
            f"[{change_color}]{q.change:+.2f}[/{change_color}]",
            f"[{change_color}]{arrow} {q.change_percent:+.2f}%[/{change_color}]",
            vol_str,
            market_cap_str,
        )

    return table
