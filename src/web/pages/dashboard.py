"""
Dashboard page - Market overview with stock table and top news.
"""
from datetime import datetime

import pandas as pd
import streamlit as st

from src.analysis.news_processor import news_processor


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _sentiment_badge(label: str) -> str:
    mapping = {
        "positive": "\U0001f7e2 积极",
        "negative": "\U0001f534 消极",
        "neutral": "\U0001f7e1 中性",
        "bullish": "\U0001f7e2 看涨",
        "bearish": "\U0001f534 看跌",
    }
    return mapping.get(label, label)


def _recommendation_badge(label: str) -> str:
    if "看涨" in label or "偏多" in label:
        return f"\U0001f7e2 {label}"
    elif "看跌" in label or "偏空" in label:
        return f"\U0001f534 {label}"
    return f"\U0001f7e1 {label}"


def _format_volume(v: int) -> str:
    """Format volume with M/B suffix."""
    if v >= 1_000_000_000:
        return f"{v / 1_000_000_000:.1f}B"
    if v >= 1_000_000:
        return f"{v / 1_000_000:.1f}M"
    if v >= 1_000:
        return f"{v / 1_000:.1f}K"
    return str(v)


def _format_market_cap(v: float) -> str:
    if v >= 1_000_000_000_000:
        return f"${v / 1_000_000_000_000:.1f}T"
    if v >= 1_000_000_000:
        return f"${v / 1_000_000_000:.1f}B"
    if v >= 1_000_000:
        return f"${v / 1_000_000:.1f}M"
    return f"${v:,.0f}"


# ---------------------------------------------------------------------------
# Page renderer
# ---------------------------------------------------------------------------
def render():
    st.header("\U0001f4ca 市场仪表盘")

    quotes = st.session_state.get("quotes", [])
    news = st.session_state.get("news", [])

    if not quotes:
        st.info("暂无行情数据，请检查网络连接或稍后刷新。")
        return

    # ---- Top metrics row ----
    total = len(quotes)
    gainers = sum(1 for q in quotes if q.change_percent > 0)
    losers = sum(1 for q in quotes if q.change_percent < 0)
    avg_change = sum(q.change_percent for q in quotes) / total
    top_gainer = max(quotes, key=lambda q: q.change_percent)
    top_loser = min(quotes, key=lambda q: q.change_percent)

    # Market sentiment from news
    positive_news = sum(1 for n in news if n.sentiment_label == "positive")
    negative_news = sum(1 for n in news if n.sentiment_label == "negative")
    if positive_news > negative_news:
        sentiment_label = "\U0001f7e2 乐观"
    elif negative_news > positive_news:
        sentiment_label = "\U0001f534 悲观"
    else:
        sentiment_label = "\U0001f7e1 中性"

    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("关注股票", f"{total} 只")
    col2.metric("上涨 / 下跌", f"\U0001f7e2 {gainers} / \U0001f534 {losers}")
    col3.metric("平均涨跌", f"{avg_change:+.2f}%")
    col4.metric("领涨", f"{top_gainer.symbol} ({top_gainer.change_percent:+.2f}%)")
    col5.metric("市场情绪", sentiment_label)

    st.divider()

    # ---- Auto-refresh ----
    refresh_col1, refresh_col2 = st.columns([1, 5])
    if refresh_col1.button("\U0001f504 刷新数据", use_container_width=True):
        st.rerun()
    refresh_col2.caption("数据每 5 分钟自动缓存更新")

    st.divider()

    # ---- Stock table ----
    st.subheader("股票行情总览")

    # Build dataframe
    rows = []
    for q in quotes:
        sym_sentiment = news_processor.get_symbol_sentiment(q.symbol, news)
        rows.append(
            {
                "代码": q.symbol,
                "名称": q.name or q.symbol,
                "价格": f"${q.price:.2f}",
                "涨跌额": f"{q.change:+.2f}",
                "涨跌幅": f"{q.change_percent:+.2f}%",
                "涨跌幅_raw": q.change_percent,
                "成交量": _format_volume(q.volume),
                "市值": _format_market_cap(q.market_cap),
                "新闻情感": _sentiment_badge(sym_sentiment.get("label", "neutral")),
                "相关新闻": sym_sentiment.get("news_count", 0),
            }
        )

    df = pd.DataFrame(rows)

    # Colour-code the change column
    def _color_change(val: str) -> str:
        try:
            pct = float(val.replace("%", "").replace("+", ""))
        except ValueError:
            return ""
        if pct > 0:
            return "color: #3fb950; font-weight: bold;"
        if pct < 0:
            return "color: #f85149; font-weight: bold;"
        return "color: #8b949e;"

    styled = df.style.format(precision=2).map(_color_change, subset=["涨跌幅"])

    # Clickable rows -- Streamlit does not natively support click on dataframe rows,
    # so we use a selectbox below the table as a workaround.
    event = st.dataframe(
        styled.drop(columns=["涨跌幅_raw"], axis=1),
        use_container_width=True,
        height=480,
        hide_index=True,
    )

    # Quick navigation to stock detail
    st.caption("在左侧导航栏选择 \"\U0001f50d 个股详情\" 查看单只股票的详细分析。")

    st.divider()

    # ---- Top 5 news ----
    st.subheader("\U0001f4f0 今日热点新闻")

    if news:
        top_news = news[:5]
        for i, article in enumerate(top_news, 1):
            sentiment_icon = {
                "positive": "\U0001f7e2",
                "negative": "\U0001f534",
                "neutral": "\U0001f7e1",
            }.get(article.sentiment_label, "\u26aa")

            symbols_tag = ""
            if article.symbols:
                symbols_tag = f" `{'`, `'.join(article.symbols[:3])}`"

            with st.container():
                cols = st.columns([1, 20, 5])
                cols[0].markdown(f"**{i}**")
                cols[1].markdown(
                    f"{sentiment_icon} [{article.title}]({article.url}){symbols_tag}"
                )
                cols[2].caption(article.source)
    else:
        st.info("暂无新闻数据。")
