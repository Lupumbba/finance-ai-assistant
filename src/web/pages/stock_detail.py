"""
Stock detail page - Individual stock analysis with charts and technical indicators.
"""
import streamlit as st
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from src.analysis.news_processor import news_processor


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _get_all_symbols():
    """Return a sorted list of all tracked symbols."""
    from config.settings import settings
    return settings.get_all_symbols()


@st.cache_data(ttl=300, show_spinner="加载历史数据...")
def _get_historical(symbol: str, period: str = "3mo"):
    """Fetch historical data for a symbol."""
    from src.data_sources.yfinance_client import YFinanceClient
    client = YFinanceClient()
    return client.get_historical(symbol, period=period)


@st.cache_data(ttl=300, show_spinner="加载技术指标...")
def _get_technical_info(symbol: str):
    """Fetch technical info from yfinance."""
    from src.data_sources.yfinance_client import YFinanceClient
    client = YFinanceClient()
    return client.get_technical_info(symbol)


@st.cache_data(ttl=300, show_spinner="加载技术信息...")
def _compute_technical_indicators(symbol: str, period: str = "3mo"):
    """Compute technical indicators from historical data."""
    from src.analysis.technical import TechnicalAnalyzer

    hist = _get_historical(symbol, period)
    if not hist or not hist.closes:
        return None, None

    ti = TechnicalAnalyzer.calculate(hist.closes, hist.volumes)
    ti.symbol = symbol
    return ti, hist


def _create_price_chart(hist, technical_info=None):
    """Create a candlestick chart with optional moving averages."""
    if not hist or not hist.dates:
        return None

    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.7, 0.3],
                        vertical_spacing=0.05)

    # Candlestick
    fig.add_trace(
        go.Candlestick(
            x=hist.dates,
            open=hist.opens,
            high=hist.highs,
            low=hist.lows,
            close=hist.closes,
            name="K线",
            increasing_line_color="#3fb950",
            decreasing_line_color="#f85149",
        ),
        row=1, col=1,
    )

    # Moving averages
    if technical_info:
        ma_colors = {"sma_20": "#58a6ff", "sma_50": "#d2a8ff", "sma_200": "#f0883e"}
        for ma_key, color in ma_colors.items():
            val = getattr(technical_info, ma_key, 0)
            if val > 0:
                fig.add_hline(y=val, line_dash="dash", line_color=color,
                              annotation_text=ma_key.upper(), row=1, col=1,
                              annotation_position="top left")

    # Volume bars
    colors = ["#3fb950" if c >= o else "#f85149" for c, o in zip(hist.closes, hist.opens)]
    fig.add_trace(
        go.Bar(x=hist.dates, y=hist.volumes, name="成交量", marker_color=colors, opacity=0.6),
        row=2, col=1,
    )

    fig.update_layout(
        title="价格走势",
        xaxis_rangeslider_visible=False,
        template="plotly_dark",
        height=600,
        margin=dict(l=40, r=20, t=40, b=20),
    )
    fig.update_yaxes(title_text="价格 (USD)", row=1, col=1)
    fig.update_yaxes(title_text="成交量", row=2, col=1)

    return fig


def _create_rsi_gauge(rsi_value: float):
    """Create an RSI gauge chart."""
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=rsi_value,
        domain={"x": [0, 1], "y": [0, 1]},
        title={"text": "RSI (14)"},
        gauge={
            "axis": {"range": [0, 100]},
            "bar": {"color": "#58a6ff"},
            "steps": [
                {"range": [0, 30], "color": "#3fb95040"},
                {"range": [30, 70], "color": "#8b949e20"},
                {"range": [70, 100], "color": "#f8514940"},
            ],
            "threshold": {
                "line": {"color": "#f0883e", "width": 3},
                "thickness": 0.8,
                "value": rsi_value,
            },
        },
    ))
    fig.update_layout(
        template="plotly_dark",
        height=250,
        margin=dict(l=20, r=20, t=40, b=20),
    )
    return fig


def _create_macd_chart(ti):
    """Create a MACD chart."""
    if not ti:
        return None

    fig = go.Figure()
    fig.add_trace(go.Bar(
        name="MACD 柱",
        x=["MACD"],
        y=[ti.macd_histogram],
        marker_color="#3fb950" if ti.macd_histogram >= 0 else "#f85149",
    ))
    fig.add_trace(go.Bar(
        name="MACD 线",
        x=["MACD"],
        y=[ti.macd_line],
        marker_color="#58a6ff",
    ))
    fig.add_trace(go.Bar(
        name="信号线",
        x=["MACD"],
        y=[ti.macd_signal],
        marker_color="#d2a8ff",
    ))

    fig.update_layout(
        title="MACD 指标",
        template="plotly_dark",
        height=250,
        margin=dict(l=20, r=20, t=40, b=20),
        barmode="group",
    )
    return fig


def _create_bollinger_chart(ti, hist):
    """Create a Bollinger Bands chart."""
    if not ti or not hist or not hist.dates:
        return None

    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=hist.dates, y=hist.closes,
        name="收盘价", line=dict(color="#58a6ff", width=2),
    ))
    fig.add_hline(y=ti.bollinger_upper, line_dash="dash", line_color="#f85149",
                  annotation_text="上轨")
    fig.add_hline(y=ti.bollinger_middle, line_dash="dash", line_color="#8b949e",
                  annotation_text="中轨")
    fig.add_hline(y=ti.bollinger_lower, line_dash="dash", line_color="#3fb950",
                  annotation_text="下轨")

    fig.update_layout(
        title="布林带",
        template="plotly_dark",
        height=300,
        margin=dict(l=40, r=20, t=40, b=20),
    )
    return fig


def _format_large_number(v):
    """Format large numbers with T/B/M suffix."""
    if not v:
        return "N/A"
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
    st.header("\U0001f50d 个股详情分析")

    symbols = _get_all_symbols()
    if not symbols:
        st.error("股票池为空，请在设置页面添加股票。")
        return

    quotes = st.session_state.get("quotes", [])
    news = st.session_state.get("news", [])

    # ---- Symbol selector ----
    col1, col2 = st.columns([3, 1])
    selected = col1.selectbox(
        "选择股票",
        options=symbols,
        format_func=lambda s: f"{s} - {next((q.name for q in quotes if q.symbol == s), s)}",
    )
    period = col2.selectbox(
        "时间范围",
        options=["1mo", "3mo", "6mo", "1y", "2y"],
        format_func=lambda p: {"1mo": "1 个月", "3mo": "3 个月", "6mo": "6 个月",
                                "1y": "1 年", "2y": "2 年"}.get(p, p),
    )

    # ---- Load data ----
    with st.spinner(f"正在加载 {selected} 的数据..."):
        try:
            ti, hist = _compute_technical_indicators(selected, period)
            tech_info = _get_technical_info(selected)
        except Exception as e:
            st.error(f"数据加载失败: {e}")
            return

    # Get quote
    quote = next((q for q in quotes if q.symbol == selected), None)

    # ---- Price & Volume chart ----
    if hist:
        st.subheader(f"\U0001f4c8 {selected} 价格走势")
        price_fig = _create_price_chart(hist, ti)
        if price_fig:
            st.plotly_chart(price_fig, use_container_width=True)
    else:
        st.warning("暂无历史数据。")

    # ---- Technical indicators ----
    st.subheader("\U0001f3af 技术指标")

    if ti:
        ind_col1, ind_col2, ind_col3 = st.columns(3)

        # RSI Gauge
        with ind_col1:
            rsi_fig = _create_rsi_gauge(ti.rsi)
            st.plotly_chart(rsi_fig, use_container_width=True)
            rsi_label = "超卖" if ti.rsi < 30 else "超买" if ti.rsi > 70 else "正常"
            st.caption(f"RSI = {ti.rsi:.1f} ({rsi_label})")

        # MACD
        with ind_col2:
            macd_fig = _create_macd_chart(ti)
            if macd_fig:
                st.plotly_chart(macd_fig, use_container_width=True)
            st.caption(
                f"MACD: {ti.macd_line:.4f} | 信号: {ti.macd_signal:.4f} | "
                f"柱: {ti.macd_histogram:.4f}"
            )

        # Signal summary
        with ind_col3:
            signal_map = {"bullish": "\U0001f7e2 看涨", "bearish": "\U0001f534 看跌",
                          "neutral": "\U0001f7e1 中性"}
            st.metric("综合信号", signal_map.get(ti.signal, ti.signal))
            st.metric("20日均线", f"${ti.sma_20:.2f}")
            st.metric("50日均线", f"${ti.sma_50:.2f}")
            st.metric("200日均线", f"${ti.sma_200:.2f}")

        # Bollinger Bands chart
        st.plotly_chart(_create_bollinger_chart(ti, hist), use_container_width=True)
    else:
        st.info("暂无技术指标数据（需要至少 30 天历史数据）。")

    # ---- Technical info from yfinance ----
    if tech_info:
        with st.expander("\U0001f4cb 更多技术信息"):
            info_cols = st.columns(4)
            info_items = [
                ("50日均价", f"${tech_info.get('fifty_day_avg', 0):.2f}"),
                ("200日均价", f"${tech_info.get('two_hundred_day_avg', 0):.2f}"),
                ("52周最高", f"${tech_info.get('fifty_two_week_high', 0):.2f}"),
                ("52周最低", f"${tech_info.get('fifty_two_week_low', 0):.2f}"),
                ("平均成交量", f"{tech_info.get('average_volume', 0):,}"),
                ("Beta", f"{tech_info.get('beta', 0):.2f}"),
                ("股息率", f"{tech_info.get('dividend_yield', 0) * 100:.2f}%" if tech_info.get('dividend_yield') else "N/A"),
                ("营收增长", f"{tech_info.get('revenue_growth', 0) * 100:.1f}%" if tech_info.get('revenue_growth') else "N/A"),
            ]
            for idx, (label, value) in enumerate(info_items):
                with info_cols[idx % 4]:
                    st.metric(label, value)

    # ---- Stock fundamentals ----
    st.subheader("\U0001f4ca 股票基本面")
    if quote:
        fund_col1, fund_col2, fund_col3, fund_col4 = st.columns(4)
        fund_col1.metric("当前价格", f"${quote.price:.2f}")
        fund_col2.metric("涨跌幅", f"{quote.change_percent:+.2f}%")
        fund_col3.metric("市值", _format_large_number(quote.market_cap))
        fund_col4.metric("P/E 比率", f"{quote.pe_ratio:.1f}" if quote.pe_ratio else "N/A")

        fund_col5, fund_col6, fund_col7, fund_col8 = st.columns(4)
        fund_col5.metric("今日最高", f"${quote.high:.2f}")
        fund_col6.metric("今日最低", f"${quote.low:.2f}")
        fund_col7.metric("开盘价", f"${quote.open:.2f}")
        fund_col8.metric("成交量", f"{quote.volume:,}")
    else:
        st.info("暂无基本面数据。")

    # ---- Related news ----
    st.subheader("\U0001f4f0 相关新闻")
    related_news = news_processor.get_news_for_symbol(selected, news)
    if related_news:
        for i, article in enumerate(related_news[:10], 1):
            sent_icon = {"positive": "\U0001f7e2", "negative": "\U0001f534",
                         "neutral": "\U0001f7e1"}.get(article.sentiment_label, "\u26aa")
            sent_label = {"positive": "积极", "negative": "消极",
                          "neutral": "中性"}.get(article.sentiment_label, "-")
            with st.container():
                cols = st.columns([1, 18, 4])
                cols[0].markdown(f"**{i}**")
                cols[1].markdown(f"{sent_icon} [{article.title}]({article.url})")
                cols[2].caption(f"{sent_label} | {article.source}")
    else:
        st.info("暂无相关新闻。")

    # ---- AI analysis button ----
    st.divider()
    st.subheader("\U0001f916 AI 分析")
    if st.button(f"\U0001f916 AI 分析 {selected}", type="primary", use_container_width=True):
        with st.spinner("AI 正在分析..."):
            try:
                from src.ai import get_ai_model
                from src.ai.base import ChatMessage

                model = get_ai_model()

                # Build stock data context
                stock_data = {}
                if quote:
                    stock_data = {
                        "symbol": quote.symbol,
                        "name": quote.name,
                        "price": quote.price,
                        "change": quote.change,
                        "change_percent": quote.change_percent,
                        "volume": quote.volume,
                        "market_cap": quote.market_cap,
                        "pe_ratio": quote.pe_ratio,
                    }

                tech_data = ti.to_dict() if ti else None

                # News summary
                news_lines = []
                for n in related_news[:5]:
                    news_lines.append(f"- {n.title} (情感: {n.sentiment_label})")
                news_summary = "\n".join(news_lines) if news_lines else "暂无相关新闻"

                response = model.analyze_stock(
                    question=f"请详细分析 {selected} 的投资价值",
                    stock_data=str(stock_data),
                    news_summary=news_summary,
                    technical_data=str(tech_data) if tech_data else None,
                )

                if response.error:
                    st.error(f"AI 分析失败: {response.error}")
                else:
                    st.markdown(response.content)
            except Exception as e:
                st.error(f"AI 分析失败: {e}")
