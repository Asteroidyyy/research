from schemas.agent_outputs import IndexOutput, NewsOutput, PositionPlan, SellPlan, StrategyOutput, TechnicalOutput


class StrategyAgent:
    def generate(self, technical: TechnicalOutput, index: IndexOutput, news: NewsOutput, risk_preference: str = "平衡") -> StrategyOutput:
        if technical.trend == "数据不足" or technical.confidence < 0.2:
            return StrategyOutput(
                decision="data_insufficient",
                summary="核心行情数据不足，不能生成有效交易计划。",
                avoid_conditions=["个股行情或技术指标不足"],
                confidence=0.0,
            )

        high_news_risk = news.risk_events and news.impact_score >= 4 and news.sentiment == "negative"
        if index.risk_level == "high" or technical.technical_rating in {"bearish", "neutral_bearish"} or high_news_risk:
            decision = "wait"
            summary = "指数、技术面或公告消息风险偏高，优先等待。"
        elif technical.technical_rating in {"bullish", "neutral_bullish"}:
            decision = "conditional_buy"
            summary = "技术面具备条件型低吸观察价值，但必须等待价格和风险条件同时满足。"
        else:
            decision = "hold"
            summary = "技术面中性，适合观察或持有，不宜主动加仓。"

        max_position = {"保守": "不超过 20%", "平衡": "不超过 30%", "激进": "不超过 40%"}.get(risk_preference, "不超过 30%")
        if index.risk_level == "medium":
            max_position = "不超过 20%-30%"

        buy_zone = technical.buy_zone
        buy_text = f"回落至 {buy_zone[0]}-{buy_zone[1]} 且止跌企稳" if len(buy_zone) == 2 else "等待支撑位确认"
        buy_conditions = [
            buy_text,
            "指数环境不继续走弱",
            "成交量未出现放量破位",
        ]
        avoid_conditions = [
            "跌破止损位仍不收回",
            "指数风险升至高位",
            "出现真实重大负面公告",
        ]
        if news.data_status in {"real", "cache"}:
            buy_conditions.append("真实新闻未出现明确负面风险")
            if news.data_status == "cache":
                avoid_conditions.append("新闻/公告来自缓存，消息面可能不是最新")
        elif news.data_status == "mock":
            avoid_conditions.append("新闻模块尚未接入真实数据，消息面风险未充分验证")
        else:
            avoid_conditions.append("新闻数据不可用，消息面风险未知")
        if high_news_risk:
            avoid_conditions.append("存在高影响负面公告或新闻事件，需等待风险释放")

        confidence = min(technical.confidence, index.confidence)
        if news.data_status in {"mock", "unavailable"}:
            confidence -= 0.15
        if news.data_status == "cache":
            confidence -= 0.08
        if high_news_risk:
            confidence -= 0.1
        return StrategyOutput(
            decision=decision,
            summary=summary,
            buy_conditions=buy_conditions,
            avoid_conditions=avoid_conditions,
            position_plan=PositionPlan(initial_position="试仓 10%-20%" if decision == "conditional_buy" else "暂不新增仓位", max_position=max_position),
            sell_plan=SellPlan(reduce_zone=technical.resistance_levels, stop_loss=technical.stop_loss),
            target=technical.resistance_levels,
            scenarios={
                "strong": "放量站上近端压力后，可按计划小幅提高仓位，但不突破最大仓位。",
                "neutral": "围绕支撑与压力震荡，等待方向确认，避免频繁追涨杀跌。",
                "weak": "跌破支撑或止损位，执行减仓或退出，等待重新企稳。",
            },
            confidence=round(max(confidence, 0.0), 2),
        )
