"""
Daily report page - Generate, display, and download daily investment reports.
"""
import json
from datetime import datetime

import pandas as pd
import streamlit as st


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _build_report(quotes, news):
    """Build the full daily report dict using ReportGenerator."""
    from src.analysis.technical import TechnicalAnalyzer
    from src.analysis.report_generator import report_generator
    from src.data_sources.yfinance_client import YFinanceClient

    # Compute technical indicators for each stock
    yf_client = YFinanceClient()
    technical_data = {}
    for q in quotes:
        try:
            hist = yf_client.get_historical(q.symbol, period="3mo")
            if hist and hist.closes:
                ti = TechnicalAnalyzer.calculate(hist.closes, hist.volumes)
                ti.symbol = q.symbol
                technical_data[q.symbol] = ti
        except Exception:
            pass

    report = report_generator.generate_daily_report(quotes, news, technical_data)
    return report


def _format_change(val):
    """Colour string for change percentages."""
    if val > 0:
        return f"\U0001f7e2 +{val:.2f}%"
    elif val < 0:
        return f"\U0001f534 {val:.2f}%"
    return f"\U0001f7e1 {val:.2f}%"


def _sentiment_emoji(label):
    return {"positive": "\U0001f7e2", "negative": "\U0001f534", "neutral": "\U0001f7e1"}.get(
        label, "\u26aa"
    )


# ---------------------------------------------------------------------------
# Page renderer
# ---------------------------------------------------------------------------
def render():
    st.header("\U0001f4f0 每日投资简报")

    quotes = st.session_state.get("quotes", [])
    news = st.session_state.get("news", [])

    # ---- Generate button ----
    col1, col2 = st.columns([1, 4])
    if col1.button("\U0001f4a1 生成报告", type="primary", use_container_width=True):
        if not quotes:
            st.error("暂无行情数据，无法生成报告。")
            return
        with st.spinner("正在生成每日投资简报，请稍候..."):
            try:
                report = _build_report(quotes, news)
                st.session_state["last_report"] = report
                st.success("报告生成完成！")
            except Exception as e:
                st.error(f"报告生成失败: {e}")

    # ---- Display report ----
    report = st.session_state.get("last_report")
    if not report:
        st.info("点击上方 \"生成报告\" 按钮以生成今日投资简报。")
        return

    st.divider()

    # ---- Market overview ----
    st.subheader("\U0001f4c8 市场概览")
    overview = report.get("market_overview", {})
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("关注股票", f"{overview.get('total', 0)} 只")
    col2.metric("上涨 / 下跌", f"\U0001f7e2 {overview.get('gainers', 0)} / \U0001f534 {overview.get('losers', 0)}")
    col3.metric("平均涨跌", f"{overview.get('avg_change', 0):+.2f}%")
    col4.metric("领涨 / 领跌", f"{overview.get('top_gainer', '-')} / {overview.get('top_loser', '-')}")

    # Market sentiment
    sentiment = report.get("market_sentiment", {})
    sent_label = sentiment.get("label", "neutral")
    sent_desc = sentiment.get("description", "")
    sent_emoji = _sentiment_emoji(sent_label)
    st.markdown(f"**{sent_emoji} 市场情绪:** {sent_desc}")

    st.divider()

    # ---- Sector-by-sector tables ----
    st.subheader("\U0001f4cb 板块行情")
    sector_reports = report.get("sector_reports", [])

    if sector_reports:
        for sector in sector_reports:
            emoji = sector.get("emoji", "")
            name = sector.get("name", "")
            stocks = sector.get("stocks", [])

            with st.expander(f"{emoji} {name} ({len(stocks)} 只)", expanded=True):
                if stocks:
                    rows = []
                    for s in stocks:
                        rec = s.get("recommendation", {})
                        sent = s.get("sentiment", {})
                        rows.append(
                            {
                                "代码": s.get("symbol", ""),
                                "名称": s.get("name", ""),
                                "价格": f"${s.get('price', 0):.2f}",
                                "涨跌幅": _format_change(s.get("change_percent", 0)),
                                "成交量": f"{s.get('volume', 0):,}",
                                "新闻情感": f"{_sentiment_emoji(sent.get('label', 'neutral'))} {sent.get('label', '-')}",
                                "建议": rec.get("label", "-"),
                            }
                        )
                    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
                else:
                    st.caption("该板块暂无数据。")
    else:
        st.info("暂无板块数据。")

    st.divider()

    # ---- Top news ----
    st.subheader("\U0001f4f0 今日重点新闻")
    top_news = report.get("top_news", [])
    if top_news:
        for i, n in enumerate(top_news, 1):
            emoji = _sentiment_emoji(n.get("sentiment_label", "neutral"))
            symbols = ", ".join(n.get("symbols", [])[:3])
            sym_tag = f" `[{symbols}]`" if symbols else ""
            st.markdown(f"**{i}.** {emoji} [{n.get('title', '')}]({n.get('url', '')}){sym_tag}")
            st.caption(f"来源: {n.get('source', '')}")
    else:
        st.info("暂无新闻数据。")

    st.divider()

    # ---- AI advice section ----
    st.subheader("\U0001f916 AI 投资建议")
    if st.button("\U0001f916 生成 AI 建议", use_container_width=True):
        with st.spinner("AI 正在分析市场数据..."):
            try:
                from src.ai import get_ai_model
                from src.ai.base import ChatMessage

                model = get_ai_model()
                stock_reports = []
                for sector in sector_reports:
                    stock_reports.extend(sector.get("stocks", []))

                response = model.generate_daily_advice(
                    market_overview=overview,
                    stock_reports=stock_reports[:10],
                    top_news="\n".join(
                        f"- {n.get('title', '')}" for n in top_news[:10]
                    ),
                )

                if response.error:
                    st.error(f"AI 分析失败: {response.error}")
                else:
                    st.markdown(response.content)
                    st.session_state["ai_advice"] = response.content
            except Exception as e:
                st.error(f"AI 建议生成失败: {e}")

    if st.session_state.get("ai_advice"):
        st.markdown("---")
        st.markdown(st.session_state["ai_advice"])

    st.divider()

    # ---- Save / Download ----
    st.subheader("\U0001f4be 保存报告")
    col1, col2 = st.columns(2)

    json_str = json.dumps(report, ensure_ascii=False, indent=2, default=str)

    col1.download_button(
        label="\U0001f4be 下载 JSON 报告",
        data=json_str,
        file_name=f"daily_report_{datetime.now().strftime('%Y%m%d')}.json",
        mime="application/json",
        use_container_width=True,
    )

    # Also offer plain-text version
    try:
        from src.analysis.report_generator import report_generator as rg
        text_report = rg.format_report_text(report)
        col2.download_button(
            label="\U0001f4c4 下载文本报告",
            data=text_report,
            file_name=f"daily_report_{datetime.now().strftime('%Y%m%d')}.txt",
            mime="text/plain",
            use_container_width=True,
        )
    except Exception:
        pass
