import streamlit as st
from agents.workflow import AnalysisWorkflow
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
    st.info("自选股批量刷新为 MVP 占位功能，后续版本接入 watchlist 配置。")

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

