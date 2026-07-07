from datetime import datetime
import config
from llm.client import LLMClient
from llm.schemas import LLMResult
from schemas.news import NewsResult
from schemas.agent_outputs import IndexOutput, NewsOutput, RiskOutput, StrategyOutput, TechnicalOutput
from schemas.data_quality import DataQualitySummary
from schemas.intent import UserIntent
from schemas.market import DataStatus
from schemas.report import AgentBundle, FinalReport


class ReportAgent:
    def __init__(self, llm_client: LLMClient | None = None):
        self.llm_client = llm_client or LLMClient()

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
        data_quality = self._build_data_quality(stock_status, index_status, news_result, technical)
        rule_report_text = self._render(intent, stock_status, index_status, news_result, technical, index, news, strategy, risk, data_quality)
        llm_result = LLMResult(enabled=False, success=False, warning="LLM disabled")
        if config.USE_LLM:
            llm_result = self.llm_client.enhance_report(
                {
                    "rule_report_text": rule_report_text,
                    "intent": intent.model_dump(mode="json"),
                    "stock_data_status": stock_status.model_dump(mode="json"),
                    "index_data_status": index_status.model_dump(mode="json"),
                    "data_quality": data_quality.model_dump(mode="json"),
                    "news_items": [item.model_dump(mode="json") for item in news_result.items[:10]],
                    "agents": {
                        "technical": technical.model_dump(mode="json"),
                        "index": index.model_dump(mode="json"),
                        "news": news.model_dump(mode="json"),
                        "strategy": strategy.model_dump(mode="json"),
                        "risk": risk.model_dump(mode="json"),
                    },
                }
            )
        report_text = llm_result.enhancement.report_text if llm_result.success and llm_result.enhancement else rule_report_text
        return FinalReport(
            intent=intent,
            stock_data_status=stock_status,
            index_data_status=index_status,
            news_source=news_result.source,
            news_updated_at=news_result.updated_at,
            news_status=news.data_status,
            selected_index_code=intent.selected_index_code,
            selected_index_name=intent.selected_index_name,
            latest_close=technical.latest_close,
            latest_trade_date=technical.latest_trade_date or stock_status.latest_trade_date,
            data_quality=data_quality,
            agents=AgentBundle(technical=technical, index=index, news=news, strategy=strategy, risk=risk),
            report_text=report_text,
            rule_report_text=rule_report_text,
            llm_enabled=llm_result.enabled,
            llm_success=llm_result.success,
            llm_warning=llm_result.warning,
        )

    def _render(self, intent, stock_status, index_status, news_result, technical, index, news, strategy, risk, data_quality) -> str:
        stock_label = f"{intent.stock_name or ''} {intent.stock_code or ''}".strip()
        conclusion = f"{stock_label} 当前结论：{strategy.summary} 风控修正后决策为 {risk.revised_decision}。"
        facts = [
            f"个股行情来源 {stock_status.source}，更新时间 {self._time(stock_status.updated_at)}。",
            f"指数行情来源 {index_status.source}，更新时间 {self._time(index_status.updated_at)}。",
            f"新闻状态 {news.data_status}。",
            f"最新交易日 {technical.latest_trade_date or stock_status.latest_trade_date}，最新收盘 {technical.latest_close}。",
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
日 K 状态提示：{stock_status.daily_bar_note}
新闻数据来源：{news_result.source}
新闻数据更新时间：{self._time(news_result.updated_at)}
新闻数据状态：{news.data_status}{"；新闻模块当前为占位数据" if news.data_status == "mock" else ""}{"；当前使用缓存，消息面可能不是最新" if news.data_status == "cache" else ""}
K 线范围：{data_quality.kline_start_date or "未知"} 至 {data_quality.kline_end_date or "未知"}
最近新闻时间：{data_quality.latest_news_publish_time or "未知"}；最近公告时间：{data_quality.latest_announcement_publish_time or "未知"}
数据质量提示：{data_quality.warnings or ["暂无额外数据质量提示"]}

【指数环境】
参考指数：{intent.selected_index_name or "未知"} {intent.selected_index_code or ""}。{intent.selected_index_note}
{index.index_trend}。支撑：{index.support_levels}；压力：{index.resistance_levels}；风险级别：{index.risk_level}。{index.trading_implication}

【个股技术面】
趋势：{technical.trend}；支撑：{technical.support_levels}；压力：{technical.resistance_levels}；成交量：{technical.volume_price_relation}；技术评级：{technical.technical_rating}。
最新收盘：{technical.latest_close}；{technical.ma_summary}；ATR14：{technical.atr14}；MA20 偏离：{technical.close_to_ma20_pct}%；5 日收益：{technical.recent_5d_return}%；20 日收益：{technical.recent_20d_return}%；20 日波动率：{technical.volatility_20d}%。

【新闻与公告】
来源：{news.source}；更新时间：{news.updated_at or "未知"}；状态：{news.data_status}。{news.trading_implication} {"当前新闻模块为占位数据，不作为真实交易依据。" if news.data_status == "mock" else ""} 重要事项：{news.important_events}；风险事项：{news.risk_events}。

【交易计划】
分析周期：{intent.period}。{strategy.period_note}
风险偏好：{intent.risk_preference}。{strategy.risk_profile_note} {risk.risk_profile_note}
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

    def _build_data_quality(
        self,
        stock_status: DataStatus,
        index_status: DataStatus,
        news_result: NewsResult,
        technical: TechnicalOutput,
    ) -> DataQualitySummary:
        warnings: list[str] = []
        latest_news_time = max((item.publish_time for item in news_result.items if not item.is_announcement and item.publish_time), default=None)
        latest_announcement_time = max((item.publish_time for item in news_result.items if item.is_announcement and item.publish_time), default=None)
        latest_any_news_time = max((item.publish_time for item in news_result.items if item.publish_time), default=None)

        if stock_status.using_cache:
            warnings.append("个股行情使用缓存。")
        if stock_status.data_status == "insufficient":
            warnings.append("个股行情数据不足。")
        if index_status.data_status == "insufficient":
            warnings.append("指数数据缺失或不足。")
        if news_result.using_cache or news_result.data_status == "cache":
            warnings.append("新闻/公告使用缓存，消息面可能不是最新。")
        if news_result.diagnostics and news_result.diagnostics.get("real_empty"):
            warnings.append("真实新闻/公告源返回为空。")
        if news_result.diagnostics and news_result.diagnostics.get("stale_filtered_count"):
            warnings.append("存在新闻/公告但发布时间较早，未纳入近期事件判断。")
        if news_result.data_status == "unavailable":
            warnings.append("新闻源不可用，新闻面分析可信度降低。")
        if latest_any_news_time and (datetime.now() - latest_any_news_time).days > 30:
            warnings.append("存在新闻/公告但发布时间较早，未作为近期事件强化判断。")
        if technical.trend == "数据不足" or technical.confidence < 0.2:
            warnings.append("技术指标样本不足或可信度偏低。")

        news_source_status = news_result.data_status
        if news_result.diagnostics and news_result.diagnostics.get("fallback") == "real_empty_cache_fallback":
            news_source_status = "real_empty_cache_fallback"
        elif news_result.data_status == "real" and not news_result.items:
            news_source_status = "real_empty"

        if news_result.data_status == "real" and any(item.is_announcement for item in news_result.items):
            announcement_status = "real"
        elif news_result.data_status == "cache" and any(item.is_announcement for item in news_result.items):
            announcement_status = "cache"
        elif news_source_status == "real_empty_cache_fallback":
            announcement_status = "cache"
        else:
            announcement_status = "unavailable"

        return DataQualitySummary(
            stock_market_status=_market_status(stock_status),
            stock_market_source=stock_status.source,
            index_market_status=_market_status(index_status),
            index_market_source=index_status.source,
            news_source_status=news_source_status,
            news_source=news_result.source,
            announcement_source_status=announcement_status,
            kline_start_date=stock_status.earliest_trade_date,
            kline_end_date=stock_status.latest_trade_date,
            latest_news_publish_time=self._time(latest_news_time) if latest_news_time else None,
            latest_announcement_publish_time=self._time(latest_announcement_time) if latest_announcement_time else None,
            warnings=warnings,
        )


def _market_status(status: DataStatus) -> str:
    if status.data_status == "fresh":
        return "real"
    if status.data_status == "cache":
        return "cache"
    return "unavailable"
