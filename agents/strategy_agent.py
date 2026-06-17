from analysis.risk_profile import get_risk_profile
from schemas.agent_outputs import IndexOutput, NewsOutput, PositionPlan, SellPlan, StrategyOutput, TechnicalOutput


class StrategyAgent:
    def generate(self, technical: TechnicalOutput, index: IndexOutput, news: NewsOutput, risk_preference: str = "平衡", period: str = "短线") -> StrategyOutput:
        profile = get_risk_profile(risk_preference)
        if technical.trend == "数据不足" or technical.confidence < 0.2:
            return StrategyOutput(
                period=period,
                risk_preference=risk_preference,
                decision="data_insufficient",
                summary="核心行情数据不足，不能生成有效交易计划。",
                avoid_conditions=["个股行情或技术指标不足"],
                risk_profile_note=_risk_profile_note(risk_preference, profile),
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

        max_position = f"不超过 {profile['max_position_cap']}"
        initial_position = f"试仓 {profile['initial_position_cap']}" if decision == "conditional_buy" else "暂不新增仓位"
        if index.risk_level == "medium":
            max_position = "不超过 20%-30%" if risk_preference != "激进" else "不超过 40%"
        if period == "短线":
            initial_position = "轻仓试错 10%-15%" if decision == "conditional_buy" else initial_position
            max_position = "不超过 20%-30%" if decision == "conditional_buy" and risk_preference != "激进" else max_position
            period_note = "短线计划强调盘中承接、放量突破和跌破止损后的快速退出。"
        else:
            initial_position = f"分批建仓 {profile['initial_position_cap']}" if decision == "conditional_buy" else initial_position
            period_note = "中线计划强调 MA20/MA60 趋势确认和分批执行，不因单日波动轻易改变结论。"

        buy_zone = technical.buy_zone
        buy_text = f"回落至 {buy_zone[0]}-{buy_zone[1]} 且止跌企稳" if len(buy_zone) == 2 else "等待支撑位确认"
        buy_conditions = [
            buy_text,
            "指数环境不继续走弱",
            "成交量未出现放量破位",
        ]
        if period == "短线":
            buy_conditions.extend(["盘中回落后有承接", "放量突破近端压力后再考虑加仓"])
        else:
            buy_conditions.extend(["收盘价维持在 MA20/MA60 趋势线上方", "分批确认而非单日追高"])
        avoid_conditions = [
            "跌破止损位仍不收回",
            "指数风险升至高位",
            "出现真实重大负面公告",
        ]
        if period == "短线":
            avoid_conditions.append("20 日波动率偏高时降低仓位并收紧执行")
        else:
            avoid_conditions.append("收盘价持续低于 MA60 时暂停中线加仓")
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
        if period == "短线" and technical.volatility_20d is not None and technical.volatility_20d > 4:
            confidence -= 0.08
        return StrategyOutput(
            period=period,
            risk_preference=risk_preference,
            decision=decision,
            summary=summary,
            buy_conditions=buy_conditions,
            avoid_conditions=avoid_conditions,
            position_plan=PositionPlan(initial_position=initial_position, max_position=max_position),
            sell_plan=SellPlan(reduce_zone=technical.resistance_levels, stop_loss=technical.stop_loss),
            target=technical.resistance_levels,
            scenarios={
                "strong": "放量站上近端压力后，可按计划小幅提高仓位，但不突破最大仓位。",
                "neutral": "围绕支撑与压力震荡，等待方向确认，避免频繁追涨杀跌。",
                "weak": "跌破支撑或止损位，执行减仓或退出，等待重新企稳。",
            },
            period_note=period_note,
            risk_profile_note=_risk_profile_note(risk_preference, profile),
            confidence=round(max(confidence, 0.0), 2),
        )


def _risk_profile_note(risk_preference: str, profile: dict) -> str:
    return f"{risk_preference}风险偏好：初始仓位上限 {profile['initial_position_cap']}，最大仓位上限 {profile['max_position_cap']}。"
