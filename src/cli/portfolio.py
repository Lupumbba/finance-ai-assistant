"""
CLI - 股票池管理
"""
import yaml
from pathlib import Path

from rich.console import Console
from rich.table import Table

from config.settings import settings
from src.utils.logger import logger

console = Console()


def list_portfolio():
    """列出当前关注的股票"""
    sectors = settings.get_symbols_by_sector()

    console.print("\n[bold cyan]📊 当前关注股票池[/bold cyan]\n")

    total = 0
    for sector_key, sector_info in sectors.items():
        stocks = sector_info["stocks"]
        total += len(stocks)

        table = Table(
            title=f"{sector_info['emoji']} {sector_info['name']} ({len(stocks)} 只)",
            show_header=True,
        )
        table.add_column("代码", style="bold cyan")
        table.add_column("名称")

        for stock in stocks:
            table.add_row(stock["symbol"], stock["name"])

        console.print(table)

    console.print(f"\n[bold]总计: {total} 只股票[/bold]\n")


def add_stock(symbol: str, name: str = None):
    """添加股票到关注列表"""
    config_path = settings.config_dir / "stocks.yaml"

    with open(config_path, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)

    # 检查是否已存在
    for sector_data in config.get("sectors", {}).values():
        for stock in sector_data.get("stocks", []):
            if stock["symbol"] == symbol:
                console.print(f"[yellow]⚠️ {symbol} 已存在于股票池中[/yellow]")
                return

    # 添加到 "other" 板块
    if "other" not in config["sectors"]:
        config["sectors"]["other"] = {
            "name": "自定义股票",
            "emoji": "⭐",
            "stocks": [],
        }

    config["sectors"]["other"]["stocks"].append({
        "symbol": symbol,
        "name": name or symbol,
    })

    with open(config_path, "w", encoding="utf-8") as f:
        yaml.dump(config, f, allow_unicode=True, default_flow_style=False)

    # 重新加载配置
    settings.__init__()

    console.print(f"[green]✅ 已添加 {symbol} 到股票池[/green]")


def remove_stock(symbol: str):
    """从关注列表移除股票"""
    config_path = settings.config_dir / "stocks.yaml"

    with open(config_path, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)

    removed = False
    for sector_data in config.get("sectors", {}).values():
        stocks = sector_data.get("stocks", [])
        new_stocks = [s for s in stocks if s["symbol"] != symbol]
        if len(new_stocks) < len(stocks):
            sector_data["stocks"] = new_stocks
            removed = True

    if not removed:
        console.print(f"[yellow]⚠️ {symbol} 不在股票池中[/yellow]")
        return

    with open(config_path, "w", encoding="utf-8") as f:
        yaml.dump(config, f, allow_unicode=True, default_flow_style=False)

    # 重新加载配置
    settings.__init__()

    console.print(f"[green]✅ 已从股票池移除 {symbol}[/green]")
