"""
Finance AI Assistant - Streamlit Web Interface
Main application entry point with multipage navigation.
"""
import sys
from pathlib import Path
from datetime import datetime

import streamlit as st

# ---------------------------------------------------------------------------
# Ensure project root is on sys.path so that config.settings and src.* imports
# work regardless of where `streamlit run` is invoked from.
# ---------------------------------------------------------------------------
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from config.settings import settings

# ---------------------------------------------------------------------------
# Page definitions
# ---------------------------------------------------------------------------
PAGES = {
    "dashboard": {"label": "\U0001f4ca 仪表盘", "module": "src.web.pages.dashboard"},
    "daily_report": {"label": "\U0001f4f0 每日简报", "module": "src.web.pages.daily_report"},
    "chat": {"label": "\U0001f4ac AI 问答", "module": "src.web.pages.chat"},
    "stock_detail": {"label": "\U0001f50d 个股详情", "module": "src.web.pages.stock_detail"},
    "settings": {"label": "\u2699\ufe0f 设置", "module": "src.web.pages.settings_page"},
}

# ---------------------------------------------------------------------------
# Custom dark-theme CSS
# ---------------------------------------------------------------------------
DARK_THEME_CSS = """
<style>
    /* -- Base overrides -- */
    .stApp {
        background-color: #0e1117;
        color: #fafafa;
    }

    /* Sidebar */
    section[data-testid="stSidebar"] {
        background-color: #161b22;
    }
    section[data-testid="stSidebar"] .stMarkdown {
        color: #c9d1d9;
    }

    /* Metric cards */
    [data-testid="stMetricValue"] {
        color: #58a6ff;
        font-size: 1.4rem;
    }
    [data-testid="stMetricLabel"] {
        color: #8b949e;
    }

    /* Dataframe */
    .stDataFrame {
        background-color: #161b22;
    }

    /* Buttons */
    .stButton > button[kind="primary"] {
        background-color: #238636;
        border-color: #2ea043;
    }
    .stButton > button[kind="secondary"] {
        background-color: #21262d;
        border-color: #30363d;
        color: #c9d1d9;
    }

    /* Chat bubbles */
    .stChatMessage {
        background-color: #161b22;
        border-radius: 8px;
    }

    /* Tabs */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
    }
    .stTabs [data-baseweb="tab"] {
        background-color: #21262d;
        border-radius: 4px 4px 0 0;
        color: #c9d1d9;
    }
    .stTabs [aria-selected="true"] {
        background-color: #0e1117;
        color: #58a6ff;
    }

    /* Selectbox / Input */
    .stSelectbox label, .stTextInput label {
        color: #c9d1d9;
    }

    /* Expander */
    .streamlit-expanderHeader {
        color: #58a6ff;
    }
</style>
"""


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _get_sentiment_emoji(label: str) -> str:
    """Return a coloured circle for a sentiment label."""
    return {"bullish": "\U0001f7e2", "bearish": "\U0001f534", "neutral": "\U0001f7e1"}.get(
        label, "\u26aa"
    )


def _get_provider_display(provider: str) -> str:
    """Map internal provider name to a friendly Chinese label."""
    mapping = {
        "openai": "OpenAI",
        "claude": "Claude",
        "deepseek": "DeepSeek",
        "ollama": "Ollama (本地)",
        "doubao": "\u8c46\u5305",
    }
    return mapping.get(provider.lower(), provider)


def _load_quotes():
    """Fetch all stock quotes with caching."""
    from src.data_sources.yfinance_client import YFinanceClient

    client = YFinanceClient()
    symbols = settings.get_all_symbols()
    return client.get_quotes(symbols)


def _load_news():
    """Fetch aggregated news with caching."""
    from src.data_sources.rss_aggregator import RSSAggregator
    from src.data_sources.yfinance_client import YFinanceClient
    from src.analysis.news_processor import news_processor

    try:
        rss = RSSAggregator()
        yf = YFinanceClient()
        rss_news = rss.get_all_news(limit=100)
        yf_news = yf.get_news(limit=50)
        all_news = news_processor.aggregate_news(rss_news=rss_news, yf_news=yf_news)
        all_news = news_processor.analyze_sentiments(all_news)
        return all_news
    except Exception as e:
        st.error(f"获取新闻失败: {e}")
        return []


def _compute_market_sentiment(quotes):
    """Compute a simple market sentiment label from quotes."""
    if not quotes:
        return "neutral", "数据不足"
    avg = sum(q.change_percent for q in quotes) / len(quotes)
    if avg > 0.5:
        return "bullish", "市场整体偏乐观"
    elif avg < -0.5:
        return "bearish", "市场整体偏悲观"
    return "neutral", "市场情绪中性"


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
def _render_sidebar():
    """Render the sidebar with navigation, info, and market summary."""
    with st.sidebar:
        st.markdown("### \U0001f3b0 AI 财经助手")
        st.caption("智能投资分析平台")

        st.divider()

        # Page navigation
        page_keys = list(PAGES.keys())
        page_labels = [PAGES[k]["label"] for k in page_keys]
        selected_idx = st.radio(
            "导航",
            range(len(page_keys)),
            format_func=lambda i: page_labels[i],
            label_visibility="collapsed",
        )
        current_page = page_keys[selected_idx]

        st.divider()

        # Current AI provider
        provider = settings.ai_provider
        st.markdown(f"**AI 提供商:** {_get_provider_display(provider)}")

        # Date
        st.markdown(f"**日期:** {datetime.now().strftime('%Y-%m-%d %H:%M')}")

        st.divider()

        # Market sentiment summary
        st.markdown("**市场情绪概览**")
        try:
            with st.spinner("加载行情..."):
                quotes = _load_quotes()
            if quotes:
                sentiment_label, sentiment_desc = _compute_market_sentiment(quotes)
                emoji = _get_sentiment_emoji(sentiment_label)
                st.markdown(f"{emoji} **{sentiment_desc}**")
                gainers = sum(1 for q in quotes if q.change_percent > 0)
                losers = sum(1 for q in quotes if q.change_percent < 0)
                avg_change = sum(q.change_percent for q in quotes) / len(quotes)
                st.caption(f"上涨 {gainers} | 下跌 {losers} | 均幅 {avg_change:+.2f}%")
            else:
                st.caption("暂无行情数据")
        except Exception as e:
            st.error(f"加载行情失败: {e}")

        # Store quotes & news in session state for downstream pages
        st.session_state["quotes"] = quotes if quotes else []
        st.session_state["news"] = _load_news()

        st.divider()
        st.caption("数据来源: Yahoo Finance / RSS")
        st.caption("免责声明: 仅供参考，不构成投资建议")

    return current_page


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    st.set_page_config(
        page_title="AI 财经助手",
        page_icon="\U0001f3b0",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    st.markdown(DARK_THEME_CSS, unsafe_allow_html=True)

    # Initialise session state keys
    for key in ("quotes", "news", "chat_history", "last_report"):
        if key not in st.session_state:
            st.session_state[key] = [] if key != "last_report" else None

    current_page = _render_sidebar()

    # Route to the selected page
    page_info = PAGES[current_page]
    try:
        mod = __import__(page_info["module"], fromlist=["render"])
        mod.render()
    except Exception as exc:
        st.error(f"页面加载失败: {exc}")


if __name__ == "__main__":
    main()
