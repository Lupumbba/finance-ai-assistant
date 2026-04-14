"""
AI Chat page - Conversational interface for stock analysis questions.
"""
import streamlit as st

from src.ai.base import ChatMessage


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _build_market_context(quotes, news):
    """Build a concise text summary of current market data for the AI context."""
    if not quotes:
        return "暂无行情数据。"

    lines = []
    lines.append(f"## 当前市场行情 ({len(quotes)} 只股票)")

    # Overview
    gainers = sum(1 for q in quotes if q.change_percent > 0)
    losers = sum(1 for q in quotes if q.change_percent < 0)
    avg_change = sum(q.change_percent for q in quotes) / len(quotes)
    lines.append(f"- 上涨: {gainers}, 下跌: {losers}, 平均涨跌: {avg_change:+.2f}%")

    # Top movers
    sorted_q = sorted(quotes, key=lambda q: abs(q.change_percent), reverse=True)
    lines.append("\n### 涨跌幅前 10")
    for q in sorted_q[:10]:
        arrow = "\U0001f4c8" if q.change_percent > 0 else "\U0001f4c9" if q.change_percent < 0 else "\u27a1\ufe0f"
        lines.append(
            f"- {arrow} {q.symbol} ({q.name}): ${q.price:.2f} ({q.change_percent:+.2f}%)"
        )

    # Top news
    if news:
        lines.append(f"\n### 最新 {min(10, len(news))} 条新闻")
        for n in news[:10]:
            sent_icon = {"positive": "\U0001f7e2", "negative": "\U0001f534", "neutral": "\U0001f7e1"}.get(
                n.sentiment_label, "\u26aa"
            )
            symbols = ", ".join(n.symbols[:3]) if n.symbols else ""
            sym_tag = f" [{symbols}]" if symbols else ""
            lines.append(f"- {sent_icon} {n.title}{sym_tag}")

    return "\n".join(lines)


def _build_stock_detail_context(symbol, quotes, news):
    """Build context for a specific stock question."""
    quote = next((q for q in quotes if q.symbol == symbol.upper()), None)
    if not quote:
        return f"未找到 {symbol} 的行情数据。"

    lines = [f"### {quote.symbol} ({quote.name})"]
    lines.append(f"- 价格: ${quote.price:.2f}")
    lines.append(f"- 涨跌: {quote.change:+.2f} ({quote.change_percent:+.2f}%)")
    lines.append(f"- 成交量: {quote.volume:,}")
    lines.append(f"- 市值: ${quote.market_cap:,.0f}")
    lines.append(f"- P/E: {quote.pe_ratio:.1f}" if quote.pe_ratio else "- P/E: N/A")

    # Related news
    related = [n for n in news if symbol.upper() in [s.upper() for s in n.symbols]]
    if related:
        lines.append(f"\n#### 相关新闻 ({len(related)} 条)")
        for n in related[:5]:
            sent_icon = {"positive": "\U0001f7e2", "negative": "\U0001f534", "neutral": "\U0001f7e1"}.get(
                n.sentiment_label, "\u26aa"
            )
            lines.append(f"- {sent_icon} {n.title}")

    return "\n".join(lines)


def _get_ai_response(messages):
    """Call the AI model and return the response string, or an error message."""
    try:
        from src.ai import get_ai_model

        model = get_ai_model()
        response = model.chat(messages, temperature=0.7, max_tokens=2000)
        if response.error:
            return f"AI 错误: {response.error}"
        return response.content
    except Exception as e:
        return f"AI 调用失败: {e}"


# ---------------------------------------------------------------------------
# Quick-action prompts
# ---------------------------------------------------------------------------
QUICK_ACTIONS = [
    {
        "label": "\U0001f4ca 今日市场总结",
        "prompt": "请总结今日美股市场整体表现，包括涨跌情况、领涨领跌板块和重要新闻。",
    },
    {
        "label": "\U0001f525 NVDA 分析",
        "prompt": "请详细分析 NVDA（英伟达）的最新行情、技术面和新闻面情况。",
    },
    {
        "label": "\U0001f4a1 科技股推荐",
        "prompt": "基于当前行情和技术指标，推荐 3-5 只值得关注的科技股，并说明理由。",
    },
]


# ---------------------------------------------------------------------------
# Page renderer
# ---------------------------------------------------------------------------
def render():
    st.header("\U0001f4ac AI 智能问答")

    quotes = st.session_state.get("quotes", [])
    news = st.session_state.get("news", [])

    # Initialise chat history
    if "chat_history" not in st.session_state:
        st.session_state["chat_history"] = []

    # ---- Quick action buttons ----
    st.subheader("快捷提问")
    qa_cols = st.columns(len(QUICK_ACTIONS))
    for idx, action in enumerate(QUICK_ACTIONS):
        if qa_cols[idx].button(action["label"], use_container_width=True):
            st.session_state["chat_pending"] = action["prompt"]

    # Process pending quick action
    pending = st.session_state.pop("chat_pending", None)
    if pending:
        _process_user_input(pending, quotes, news)

    st.divider()

    # ---- Chat history ----
    chat_container = st.container()

    with chat_container:
        for msg in st.session_state["chat_history"]:
            role = msg["role"]
            content = msg["content"]
            avatar = "\U0001f916" if role == "assistant" else "\U0001f464"
            with st.chat_message(role, avatar=avatar):
                st.markdown(content)

    # ---- Chat input ----
    if prompt := st.chat_input("请输入您的投资问题..."):
        _process_user_input(prompt, quotes, news)


def _process_user_input(prompt, quotes, news):
    """Handle a user message: display it, build context, call AI, display response."""
    # Show user message
    st.session_state["chat_history"].append({"role": "user", "content": prompt})

    # Build system context with market data
    market_context = _build_market_context(quotes, news)

    system_msg = ChatMessage(
        role="system",
        content=(
            "你是一个专业的金融分析师 AI 助手。请用中文回答用户的问题。"
            "基于提供的实时市场数据给出有数据支撑的分析。"
            "明确标注风险提示，你的分析仅供参考，不构成投资建议。\n\n"
            f"以下是当前市场数据：\n{market_context}"
        ),
    )

    # Build message list for AI
    messages = [system_msg]
    for msg in st.session_state["chat_history"]:
        messages.append(ChatMessage(role=msg["role"], content=msg["content"]))

    # Call AI with spinner
    with st.spinner("AI 正在思考..."):
        response_text = _get_ai_response(messages)

    st.session_state["chat_history"].append({"role": "assistant", "content": response_text})
