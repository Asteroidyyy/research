import streamlit as st
from agents.workflow import AnalysisWorkflow
from data_providers.market_data_provider import MarketDataProvider
from data_providers.news_provider import NewsProvider
from data_providers.stock_mapping import resolve_stock
from data_providers.watchlist import get_watchlist_stocks
from storage.db import init_db
from storage.news_repository import NewsRepository
from storage.report_repository import ReportRepository


def _render_news_items(code: str, name: str | None, fallback_status: str) -> None:
    if not code:
        st.caption("当前无可用真实新闻/公告数据。")
        return
    only_announcements = st.checkbox("只看公告", value=False)
    only_risk = st.checkbox("只看风险事件", value=False)
    include_cache = st.checkbox("包含缓存数据", value=True)

    items = NewsRepository().get_recent_news_items(
        code,
        days=30,
        only_announcements=only_announcements,
        only_risk_events=only_risk,
        limit=10,
    )
    result_status = "cache" if items and include_cache else fallback_status
    if not include_cache:
        items = []

    if not items:
        st.caption("当前无可用真实新闻/公告数据。")
        if fallback_status == "mock":
            st.warning("当前为 mock，占位数据，不作为真实交易依据。")
        elif fallback_status == "cache":
            st.info("当前展示为缓存数据。")
        return

    if result_status == "cache":
        st.info("当前展示为缓存数据。")
    elif result_status == "mock":
        st.warning("当前为 mock，占位数据，不作为真实交易依据。")

    rows = []
    for item in items:
        rows.append(
            {
                "publish_time": item.publish_time.isoformat(timespec="seconds") if item.publish_time else "",
                "source": item.source,
                "title": item.title,
                "is_announcement": item.is_announcement,
                "event_type": item.event_type or "",
                "sentiment": item.sentiment,
                "impact_score": item.impact_score,
                "data_status": result_status,
                "using_cache": result_status == "cache",
                "url": item.url or "",
            }
        )
    st.dataframe(rows, use_container_width=True)
    for row in rows:
        if row["url"]:
            st.markdown(f"[{row['title']}]({row['url']})")


def _render_data_quality(report) -> None:
    quality = report.data_quality
    st.subheader("数据来源与质量")
    st.write(
        {
            "个股行情": f"{quality.stock_market_status} / {quality.stock_market_source}",
            "指数行情": f"{quality.index_market_status} / {quality.index_market_source}",
            "新闻来源": f"{quality.news_source_status} / {quality.news_source}",
            "公告状态": quality.announcement_source_status,
            "K线范围": f"{quality.kline_start_date or '未知'} 至 {quality.kline_end_date or '未知'}",
            "最近新闻": quality.latest_news_publish_time or "未知",
            "最近公告": quality.latest_announcement_publish_time or "未知",
            "是否使用缓存": "是" if report.stock_data_status.using_cache or report.news_status == "cache" else "否",
        }
    )
    if quality.warnings:
        st.warning("；".join(quality.warnings))


st.set_page_config(page_title="AI 股票交易研究 Agent MVP", layout="wide")
st.title("AI 股票交易研究 Agent MVP")

init_db()

if "workflow" not in st.session_state:
    st.session_state.workflow = AnalysisWorkflow()

query = st.text_area("用户问题", placeholder="例如：分析润泽科技，明天低开能不能低吸？", height=100)
stock_code = st.text_input("股票代码（可选）", placeholder="例如：300442")
period = st.selectbox("分析周期", ["短线", "中线"], index=0)
risk_preference = st.selectbox("风险偏好", ["保守", "平衡", "激进"], index=1)

col1, col2, col3, col4 = st.columns(4)
start = col1.button("开始分析", type="primary")
refresh = col2.button("刷新当前股票数据")
watchlist = col3.button("刷新自选股数据")
refresh_news = col4.button("刷新新闻/公告")

if watchlist:
    provider = MarketDataProvider()
    rows = []
    with st.spinner("正在刷新自选股数据..."):
        for item in get_watchlist_stocks():
            try:
                result = provider.get_stock_daily(item["code"], item.get("name"), force_refresh=True)
                rows.append(
                    {
                        "symbol": item["code"],
                        "name": item.get("name", ""),
                        "status": result.status.data_status,
                        "source": result.status.source,
                        "updated_at": result.status.updated_at.isoformat(timespec="seconds") if result.status.updated_at else "未知",
                        "rows": len(result.data),
                        "message": result.status.message,
                    }
                )
            except Exception as exc:
                rows.append(
                    {
                        "symbol": item["code"],
                        "name": item.get("name", ""),
                        "status": "error",
                        "source": "unknown",
                        "updated_at": "未知",
                        "rows": 0,
                        "message": str(exc),
                    }
                )
    st.subheader("自选股刷新结果")
    st.dataframe(rows, use_container_width=True)

if refresh_news:
    code, name = resolve_stock(query, stock_code.strip() or None)
    if not code:
        st.error("请输入可识别的股票代码或内置股票名称后再刷新新闻/公告。")
    else:
        result = NewsProvider().fetch(code, name, force_refresh=True)
        st.subheader("新闻/公告刷新结果")
        st.write(
            {
                "symbol": code,
                "name": name or "",
                "status": result.data_status,
                "source": result.source,
                "updated_at": result.updated_at.isoformat(timespec="seconds") if result.updated_at else "未知",
                "rows": len(result.items),
                "message": result.message,
            }
        )

if start or refresh:
    if not query.strip() and not stock_code.strip():
        st.error("请输入用户问题或股票代码。")
    else:
        with st.spinner("正在获取数据并运行 Agent 工作流..."):
            report, error, report_id = st.session_state.workflow.run(
                query=query.strip() or f"分析 {stock_code.strip()}",
                stock_code=stock_code.strip() or None,
                period=period,
                risk_preference=risk_preference,
                force_refresh=refresh,
            )
        if error:
            st.error(error)
        elif report:
            st.success(f"分析完成，报告已保存到 SQLite，报告 ID：{report_id}")
            st.caption(f"参考指数：{report.intent.selected_index_name} {report.intent.selected_index_code}。{report.intent.selected_index_note}")
            st.caption(
                f"LLM 解释层：{'启用' if report.llm_enabled else '关闭'}；"
                f"状态：{'成功' if report.llm_success else '规则版报告'}"
                f"{'；' + report.llm_warning if report.llm_warning else ''}"
            )
            _render_data_quality(report)
            st.subheader("最终中文报告")
            st.markdown(report.report_text)
            if report.llm_enabled and report.rule_report_text and report.report_text != report.rule_report_text:
                with st.expander("规则版原始报告"):
                    st.markdown(report.rule_report_text)
            st.caption(
                f"行情更新时间：{report.stock_data_status.updated_at or '未知'}；"
                f"是否使用缓存：{'是' if report.stock_data_status.using_cache else '否'}"
            )

            agents = report.agents
            with st.expander("TechnicalAgent 输出"):
                st.json(agents.technical.model_dump(mode="json"))
            with st.expander("IndexAgent 输出"):
                st.json(agents.index.model_dump(mode="json"))
            with st.expander("NewsAgent 输出"):
                st.json(agents.news.model_dump(mode="json"))
            with st.expander("StrategyAgent 输出"):
                st.json(agents.strategy.model_dump(mode="json"))
            with st.expander("RiskAgent 输出"):
                st.json(agents.risk.model_dump(mode="json"))

            with st.expander("新闻/公告原始条目"):
                _render_news_items(report.intent.stock_code or "", report.intent.stock_name, report.news_status)

st.subheader("最近报告")
repo = ReportRepository()
recent_reports = repo.list_recent(5)
if recent_reports:
    st.dataframe(
        [
            {
                "id": row["id"],
                "created_at": row["created_at"],
                "stock_code": row["stock_code"],
                "stock_name": row["stock_name"],
                "query": row["query"],
            }
            for row in recent_reports
        ],
        use_container_width=True,
    )
else:
    st.caption("暂无历史报告。")

current_code, _ = resolve_stock(query, stock_code.strip() or None)
if current_code:
    latest = repo.get_latest_by_stock(current_code)
    if latest:
        import json

        metadata = json.loads(latest["metadata_json"])
        strategy = metadata.get("agents", {}).get("strategy", {})
        risk = metadata.get("agents", {}).get("risk", {})
        st.caption(
            f"当前股票上次报告：{latest['created_at']}；"
            f"decision={strategy.get('decision', '未知')}；risk_level={risk.get('risk_level', '未知')}"
        )
