from agents.index_agent import IndexAgent
from agents.news_agent import NewsAgent
from agents.orchestrator import OrchestratorAgent
from agents.report_agent import ReportAgent
from agents.risk_agent import RiskAgent
from agents.strategy_agent import StrategyAgent
from agents.technical_agent import TechnicalAgent
from data_providers.index_selector import DEFAULT_INDEX, select_reference_index
from data_providers.market_data_provider import MarketDataProvider
from data_providers.news_provider import NewsProvider
from schemas.report import FinalReport
from storage.db import init_db
from storage.report_repository import ReportRepository


class AnalysisWorkflow:
    def __init__(self):
        self.orchestrator = OrchestratorAgent()
        self.market = MarketDataProvider()
        self.news_provider = NewsProvider()
        self.technical_agent = TechnicalAgent()
        self.index_agent = IndexAgent()
        self.news_agent = NewsAgent()
        self.strategy_agent = StrategyAgent()
        self.risk_agent = RiskAgent()
        self.report_agent = ReportAgent()
        self.report_repo = ReportRepository()

    def run(
        self,
        query: str,
        stock_code: str | None = None,
        period: str = "短线",
        risk_preference: str = "平衡",
        force_refresh: bool = False,
    ) -> tuple[FinalReport | None, str | None, int | None]:
        init_db()
        intent = self.orchestrator.parse(query, stock_code, period, risk_preference)
        if intent.status != "ok":
            return None, intent.message, None

        selected_index = select_reference_index(intent.stock_code or "")
        intent.selected_index_code = selected_index["code"]
        intent.selected_index_name = selected_index["name"]

        stock_result = self.market.get_stock_daily(intent.stock_code or "", intent.stock_name, force_refresh=force_refresh)
        index_result = self.market.get_index_daily(selected_index["code"], selected_index["name"], force_refresh=force_refresh)
        if index_result.status.data_status == "insufficient" and selected_index["code"] != DEFAULT_INDEX["code"]:
            fallback = self.market.get_index_daily(DEFAULT_INDEX["code"], DEFAULT_INDEX["name"], force_refresh=force_refresh)
            if fallback.status.data_status != "insufficient":
                intent.selected_index_note = (
                    f"参考指数 {selected_index['name']}({selected_index['code']}) 获取失败，"
                    f"已降级使用 {DEFAULT_INDEX['name']}({DEFAULT_INDEX['code']})。"
                )
                intent.selected_index_code = DEFAULT_INDEX["code"]
                intent.selected_index_name = DEFAULT_INDEX["name"]
                index_result = fallback
            else:
                intent.selected_index_note = f"参考指数 {selected_index['name']}({selected_index['code']}) 获取失败，且默认指数也不可用。"

        news_result = self.news_provider.fetch(intent.stock_code or "", intent.stock_name, force_refresh=force_refresh)

        technical = self.technical_agent.analyze(stock_result.data, intent.period)
        index = self.index_agent.analyze(index_result.data)
        news = self.news_agent.analyze(news_result)
        strategy = self.strategy_agent.generate(technical, index, news, risk_preference, intent.period)
        risk = self.risk_agent.check(technical, index, news, strategy, risk_preference)
        report = self.report_agent.build(
            intent=intent,
            stock_status=stock_result.status,
            index_status=index_result.status,
            news_result=news_result,
            technical=technical,
            index=index,
            news=news,
            strategy=strategy,
            risk=risk,
        )
        report_id = self.report_repo.save(report)
        return report, None, report_id
