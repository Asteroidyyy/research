import streamlit as st
from agents.workflow import AnalysisWorkflow
from data_providers.market_data_provider import MarketDataProvider
from data_providers.news_provider import NewsProvider
from data_providers.stock_mapping import resolve_stock
from data_providers.watchlist import get_watchlist_stocks
from storage.db import init_db
from storage.report_repository import ReportRepository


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
            st.subheader("最终中文报告")
            st.markdown(report.report_text)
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
