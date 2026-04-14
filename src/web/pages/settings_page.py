"""
Settings page - AI provider selection, API key status, stock pool management.
"""
import os
import yaml
from pathlib import Path

import pandas as pd
import streamlit as st

from config.settings import settings


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
PROVIDER_OPTIONS = {
    "openai": {"label": "OpenAI", "key_env": "OPENAI_API_KEY", "model_env": "OPENAI_MODEL"},
    "claude": {"label": "Claude (Anthropic)", "key_env": "CLAUDE_API_KEY", "model_env": "CLAUDE_MODEL"},
    "deepseek": {"label": "DeepSeek", "key_env": "DEEPSEEK_API_KEY", "model_env": "DEEPSEEK_MODEL"},
    "doubao": {"label": "\u8c46\u5305 (Doubao)", "key_env": "DOUBAO_API_KEY", "model_env": "DOUBAO_MODEL"},
    "ollama": {"label": "Ollama (\u672c\u5730)", "key_env": None, "model_env": "OLLAMA_MODEL"},
}


def _key_status(env_var: str) -> tuple[str, str]:
    """Return (status_text, icon) for an API key environment variable."""
    val = os.getenv(env_var, "")
    if val:
        masked = val[:6] + "..." + val[-4:] if len(val) > 10 else val[:3] + "..."
        return masked, "\u2705"
    return "未配置", "\u274c"


def _get_stocks_config_path() -> Path:
    return settings.config_dir / "stocks.yaml"


def _load_stocks_yaml() -> dict:
    path = _get_stocks_config_path()
    if path.exists():
        with open(path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}
    return {}


def _save_stocks_yaml(data: dict):
    path = _get_stocks_config_path()
    with open(path, "w", encoding="utf-8") as f:
        yaml.dump(data, f, allow_unicode=True, default_flow_style=False, sort_keys=False)


# ---------------------------------------------------------------------------
# Page renderer
# ---------------------------------------------------------------------------
def render():
    st.header("\u2699\ufe0f 系统设置")

    # ---- AI Provider ----
    st.subheader("\U0001f916 AI 提供商")

    current_provider = settings.ai_provider
    provider_labels = {k: v["label"] for k, v in PROVIDER_OPTIONS.items()}

    new_provider = st.selectbox(
        "选择 AI 提供商",
        options=list(PROVIDER_OPTIONS.keys()),
        format_func=lambda k: provider_labels[k],
        index=list(PROVIDER_OPTIONS.keys()).index(current_provider)
        if current_provider in PROVIDER_OPTIONS else 0,
    )

    if new_provider != current_provider:
        st.info(
            f"切换 AI 提供商需要设置环境变量 AI_PROVIDER={new_provider} 并重启应用。"
        )

    st.divider()

    # ---- API Key Status ----
    st.subheader("\U0001f511 API 密钥状态")

    key_cols = st.columns(len(PROVIDER_OPTIONS))
    for idx, (key, info) in enumerate(PROVIDER_OPTIONS.items()):
        with key_cols[idx]:
            is_current = key == current_provider
            header = f"**{info['label']}**"
            if is_current:
                header += " (\u2b50 当前)"

            st.markdown(header)

            if info["key_env"]:
                val, icon = _key_status(info["key_env"])
                st.markdown(f"{icon} `{info['key_env']}`: {val}")
            else:
                st.markdown("\u2705 无需 API 密钥（本地模型）")

            # Show model name
            model_val = os.getenv(info["model_env"], "")
            if model_val:
                st.caption(f"模型: {model_val}")
            else:
                st.caption(f"模型: 默认")

    st.divider()

    # ---- Current configuration overview ----
    st.subheader("\U0001f4cb 当前配置概览")

    config_data = {
        "配置项": [
            "AI 提供商",
            "OpenAI 模型",
            "OpenAI Base URL",
            "Claude 模型",
            "DeepSeek 模型",
            "DeepSeek Base URL",
            "\u8c46\u5305模型",
            "Ollama Base URL",
            "Ollama 模型",
            "新闻缓存(秒)",
            "行情缓存(秒)",
            "分析缓存(秒)",
            "Web 端口",
            "API 端口",
            "日志级别",
        ],
        "值": [
            settings.ai_provider,
            settings.openai_model,
            settings.openai_base_url,
            settings.claude_model,
            settings.deepseek_model,
            settings.deepseek_base_url,
            settings.doubao_model,
            settings.ollama_base_url,
            settings.ollama_model,
            str(settings.cache_expire_news),
            str(settings.cache_expire_quotes),
            str(settings.cache_expire_analysis),
            str(settings.web_port),
            str(settings.api_port),
            settings.log_level,
        ],
    }
    st.dataframe(pd.DataFrame(config_data), use_container_width=True, hide_index=True)

    st.divider()

    # ---- Stock pool management ----
    st.subheader("\U0001f4c8 股票池管理")

    stocks_config = _load_stocks_yaml()
    sectors = stocks_config.get("sectors", {})

    total_stocks = sum(len(s.get("stocks", [])) for s in sectors.values())
    st.metric("当前关注股票", f"{total_stocks} 只 ({len(sectors)} 个板块)")

    # Display stocks by sector
    for sector_key, sector_data in sectors.items():
        emoji = sector_data.get("emoji", "")
        name = sector_data.get("name", sector_key)
        stocks = sector_data.get("stocks", [])

        with st.expander(f"{emoji} {name} ({len(stocks)} 只)"):
            if stocks:
                rows = []
                for s in stocks:
                    rows.append({"代码": s["symbol"], "名称": s.get("name", "")})
                st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
            else:
                st.caption("该板块暂无股票。")

    # ---- Add stock ----
    st.divider()
    st.markdown("### 添加股票")

    add_col1, add_col2, add_col3 = st.columns([2, 2, 1])
    new_symbol = add_col1.text_input("股票代码", placeholder="例如: AAPL", key="add_symbol")
    new_name = add_col2.text_input("股票名称", placeholder="例如: Apple", key="add_name")
    target_sector = add_col3.selectbox(
        "目标板块",
        options=list(sectors.keys()),
        format_func=lambda k: f"{sectors[k].get('emoji', '')} {sectors[k].get('name', k)}",
    )

    if st.button("\u2795 添加股票", use_container_width=True):
        if not new_symbol or not new_name:
            st.error("请输入股票代码和名称。")
        elif new_symbol.upper() in settings.get_all_symbols():
            st.warning(f"{new_symbol.upper()} 已在股票池中。")
        else:
            stocks_config.setdefault("sectors", {}).setdefault(target_sector, {}).setdefault("stocks", []).append(
                {"symbol": new_symbol.upper(), "name": new_name}
            )
            try:
                _save_stocks_yaml(stocks_config)
                st.success(f"已添加 {new_symbol.upper()} ({new_name}) 到 {sectors[target_sector].get('name', target_sector)}。")
                st.rerun()
            except Exception as e:
                st.error(f"保存失败: {e}")

    # ---- Remove stock ----
    st.markdown("### 移除股票")

    all_symbols = settings.get_all_symbols()
    if all_symbols:
        remove_col1, remove_col2 = st.columns([2, 1])
        remove_symbol = remove_col1.selectbox(
            "选择要移除的股票",
            options=all_symbols,
            format_func=lambda s: f"{s} - {settings.get_stock_name(s)}",
            key="remove_symbol",
        )
        if remove_col2.button("\u274c 移除", use_container_width=True):
            removed = False
            for sector_key, sector_data in stocks_config.get("sectors", {}).items():
                stocks_list = sector_data.get("stocks", [])
                original_len = len(stocks_list)
                sector_data["stocks"] = [s for s in stocks_list if s["symbol"] != remove_symbol]
                if len(sector_data["stocks"]) < original_len:
                    removed = True
            if removed:
                try:
                    _save_stocks_yaml(stocks_config)
                    st.success(f"已移除 {remove_symbol}。")
                    st.rerun()
                except Exception as e:
                    st.error(f"保存失败: {e}")
            else:
                st.warning(f"未找到 {remove_symbol}。")

    st.divider()
    st.caption("提示: 修改股票池后需要刷新页面以加载最新数据。")
