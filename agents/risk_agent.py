from schemas.agent_outputs import IndexOutput, NewsOutput, RiskOutput, StrategyOutput, TechnicalOutput


class RiskAgent:
    def check(self, technical: TechnicalOutput, index: IndexOutput, news: NewsOutput, strategy: StrategyOutput) -> RiskOutput:
        flags: list[str] = []
        invalid: list[str] = []

        if strategy.decision == "data_insufficient" or technical.trend == "数据不足":
            flags.append("核心数据不足")
        if strategy.sell_plan.stop_loss is None:
            flags.append("交易计划缺少止损位")
            invalid.append("无止损不允许执行交易计划")
        if index.risk_level == "high":
            flags.append("大盘风险高")
        if news.data_status == "mock":
            flags.append("新闻模块尚未接入真实数据，消息面风险未充分验证。")
        if news.data_status == "unavailable":
            flags.append("消息面未验证：新闻/公告数据不可用")
        if news.data_status == "cache":
            flags.append("新闻/公告来自缓存，消息面可能不是最新")
        if news.risk_events:
            flags.extend([f"消息面风险：{event}" for event in news.risk_events])
        if news.sentiment == "negative":
            flags.append("新闻风险偏负面")
        if technical.technical_rating == "bearish":
            flags.append("技术面 bearish")
        if "40%" in strategy.position_plan.max_position:
            flags.append("仓位计划偏激进")

        if "核心数据不足" in flags:
            revised_decision = "data_insufficient"
            risk_level = "high"
            revised_position = "不建议建仓"
        elif "大盘风险高" in flags or "技术面 bearish" in flags or "新闻风险偏负面" in flags or (news.impact_score >= 4 and news.sentiment == "negative"):
            revised_decision = "avoid" if "技术面 bearish" in flags or (news.impact_score >= 4 and news.sentiment == "negative") else "wait"
            risk_level = "high"
            revised_position = "降低至 0%-10% 观察仓"
        elif flags:
            revised_decision = "wait" if strategy.decision == "conditional_buy" else strategy.decision
            risk_level = "medium"
            revised_position = "降低一档仓位"
        else:
            revised_decision = strategy.decision
            risk_level = "low" if index.risk_level == "low" else "medium"
            revised_position = strategy.position_plan.max_position

        return RiskOutput(
            risk_level=risk_level,
            risk_flags=flags,
            revised_decision=revised_decision,
            revised_position=revised_position,
            invalid_conditions=invalid,
            final_warning="本报告仅用于交易研究辅助，不构成投资建议；任何交易必须设置止损并控制仓位。",
        )
