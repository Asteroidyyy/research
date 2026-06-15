from datetime import datetime
from data_providers.news_provider import NewsResult
from schemas.agent_outputs import IndexOutput, NewsOutput, RiskOutput, StrategyOutput, TechnicalOutput
from schemas.intent import UserIntent
from schemas.market import DataStatus
from schemas.report import AgentBundle, FinalReport


class ReportAgent:
    def build(
        self,
        intent: UserIntent,
        stock_status: DataStatus,
        index_status: DataStatus,
        news_result: NewsResult,
        technical: TechnicalOutput,
        index: IndexOutput,
        news: NewsOutput,
        strategy: StrategyOutput,
        risk: RiskOutput,
    ) -> FinalReport:
        report_text = self._render(intent, stock_status, index_status, news_result, technical, index, news, strategy, risk)
        return FinalReport(
            intent=intent,
            stock_data_status=stock_status,
            index_data_status=index_status,
            news_source=news_result.source,
            news_updated_at=news_result.updated_at,
            agents=AgentBundle(technical=technical, index=index, news=news, strategy=strategy, risk=risk),
            report_text=report_text,
        )

    def _render(self, intent, stock_status, index_status, news_result, technical, index, news, strategy, risk) -> str:
        stock_label = f"{intent.stock_name or ''} {intent.stock_code or ''}".strip()
        conclusion = f"{stock_label} 当前结论：{strategy.summary} 风控修正后决策为 {risk.revised_decision}。"
        facts = [
            f"个股行情来源 {stock_status.source}，更新时间 {self._time(stock_status.updated_at)}。",
            f"指数行情来源 {index_status.source}，更新时间 {self._time(index_status.updated_at)}。",
            f"新闻状态 {news.data_status}。",
        ]
        guesses = [
            f"指数环境判断为 {index.market_state}。",
            f"个股技术趋势判断为 {technical.trend}。",
        ]
        advice = [
            "仅在买入条件同时满足时考虑执行计划。",
            f"止损位参考 {strategy.sell_plan.stop_loss}。",
            f"仓位建议：{risk.revised_position}。",
        ]
        return f"""【核心结论】
{conclusion}

【数据状态】
行情数据来源：{stock_status.source}
行情数据更新时间：{self._time(stock_status.updated_at)}
是否使用缓存：{"是" if stock_status.using_cache else "否"}
新闻数据来源：{news_result.source}
新闻数据更新时间：{self._time(news_result.updated_at)}
新闻数据状态：{news.data_status}{"；新闻模块当前为占位数据" if news.data_status == "mock" else ""}

【指数环境】
{index.index_trend}。支撑：{index.support_levels}；压力：{index.resistance_levels}；风险级别：{index.risk_level}。{index.trading_implication}

【个股技术面】
趋势：{technical.trend}；支撑：{technical.support_levels}；压力：{technical.resistance_levels}；成交量：{technical.volume_price_relation}；技术评级：{technical.technical_rating}。

【新闻与公告】
{news.trading_implication} 重要事项：{news.important_events}；风险事项：{news.risk_events}。

【交易计划】
买入区间：{technical.buy_zone}
加仓条件：{strategy.buy_conditions}
减仓条件：{strategy.sell_plan.reduce_zone}
止损位：{strategy.sell_plan.stop_loss}
目标价：{strategy.target}
仓位建议：{risk.revised_position}

【情景推演】
强势情景：{strategy.scenarios.get("strong", "")}
震荡情景：{strategy.scenarios.get("neutral", "")}
弱势情景：{strategy.scenarios.get("weak", "")}

【风险提示】
{risk.risk_flags or ["暂无额外风险标记"]}。{risk.final_warning}

【事实、推测与建议区分】
事实：{facts}
推测：{guesses}
建议：{advice}
"""

    def _time(self, value: datetime | None) -> str:
        if not value:
            return "未知"
        return value.isoformat(timespec="seconds")

