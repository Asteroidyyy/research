import pandas as pd
from analysis.indicators import add_basic_indicators
from analysis.support_resistance import calculate_support_resistance
from schemas.agent_outputs import IndexOutput


class IndexAgent:
    def analyze(self, df: pd.DataFrame) -> IndexOutput:
        if df is None or df.empty or len(df) < 20:
            return IndexOutput()

        enriched = add_basic_indicators(df)
        latest = enriched.iloc[-1]
        close = float(latest["close"])
        ma20 = latest.get("ma20")
        ma60 = latest.get("ma60")
        support, resistance = calculate_support_resistance(enriched)

        if pd.notna(ma20) and pd.notna(ma60) and close > ma20 > ma60:
            trend = "指数处于中短期均线之上"
            state = "偏多环境"
            risk = "low"
            implication = "指数环境支持轻仓到中等仓位参与，但仍需遵守个股止损。"
            confidence = 0.72
        elif pd.notna(ma20) and close >= ma20:
            trend = "指数短线站上 MA20，但中期趋势仍需确认"
            state = "震荡偏多"
            risk = "medium"
            implication = "可做条件型交易，避免追高。"
            confidence = 0.62
        elif pd.notna(ma20) and close < ma20:
            trend = "指数低于 MA20"
            state = "弱势或震荡环境"
            risk = "high"
            implication = "大盘风险偏高，优先等待或降低仓位。"
            confidence = 0.65
        else:
            trend = "指数均线数据不足"
            state = "数据不足"
            risk = "high"
            implication = "指数环境不明，降低交易积极性。"
            confidence = 0.2

        return IndexOutput(
            market_state=state,
            index_trend=trend,
            support_levels=support,
            resistance_levels=resistance,
            risk_level=risk,
            trading_implication=implication,
            confidence=confidence,
        )

