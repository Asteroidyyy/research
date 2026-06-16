import streamlit as st
from agents.workflow import AnalysisWorkflow
from data_providers.market_data_provider import MarketDataProvider
from data_providers.watchlist import get_watchlist_stocks
from storage.db import init_db


st.set_page_config(page_title="AI 股票交易研究 Agent MVP", layout="wide")
st.title("AI 股票交易研究 Agent MVP")

init_db()

if "workflow" not in st.session_state:
    st.session_state.workflow = AnalysisWorkflow()

query = st.text_area("用户问题", placeholder="例如：分析润泽科技，明天低开能不能低吸？", height=100)
stock_code = st.text_input("股票代码（可选）", placeholder="例如：300442")
period = st.selectbox("分析周期", ["短线", "中线"], index=0)
risk_preference = st.selectbox("风险偏好", ["保守", "平衡", "激进"], index=1)

col1, col2, col3 = st.columns(3)
start = col1.button("开始分析", type="primary")
refresh = col2.button("刷新当前股票数据")
watchlist = col3.button("刷新自选股数据")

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
