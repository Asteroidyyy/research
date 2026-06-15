import pandas as pd
from analysis.indicators import add_basic_indicators
from analysis.scoring import technical_score
from analysis.support_resistance import calculate_support_resistance
from schemas.agent_outputs import TechnicalOutput


class TechnicalAgent:
    def analyze(self, df: pd.DataFrame) -> TechnicalOutput:
        if df is None or df.empty or len(df) < 20:
            return TechnicalOutput(reasoning=["个股日 K 数据不足 20 条，无法形成有效技术判断。"])

        enriched = add_basic_indicators(df)
        latest = enriched.iloc[-1]
        score = technical_score(enriched)
        support, resistance = calculate_support_resistance(enriched)
        close = float(latest["close"])
        ma20 = latest.get("ma20")
        ma60 = latest.get("ma60")

        if pd.notna(ma20) and pd.notna(ma60) and close > ma20 > ma60:
            trend = "上升"
            rating = "bullish"
        elif pd.notna(ma20) and close > ma20:
            trend = "震荡偏强"
            rating = "neutral_bullish"
        elif pd.notna(ma20) and close < ma20 and score < 0.35:
            trend = "下跌"
            rating = "bearish"
        else:
            trend = "震荡"
            rating = "neutral"

        volume_mean = latest.get("volume_mean_20")
        if pd.notna(volume_mean) and volume_mean > 0:
            if latest["volume"] > volume_mean * 1.3 and latest["close"] >= enriched.iloc[-2]["close"]:
                volume_price = "放量上涨，短线承接较强。"
            elif latest["volume"] > volume_mean * 1.3 and latest["close"] < enriched.iloc[-2]["close"]:
                volume_price = "放量下跌，需警惕抛压。"
            else:
                volume_price = "成交量接近均值，量价信号中性。"
        else:
            volume_price = "成交量均值不足，量价关系参考价值有限。"

        stop_loss = round(min(support) * 0.98, 2) if support else round(close * 0.93, 2)
        buy_zone = [round(support[-1], 2), round(close, 2)] if support else []
        reasoning = [
            f"最新收盘价 {close:.2f}，MA20 为 {ma20:.2f}。" if pd.notna(ma20) else f"最新收盘价 {close:.2f}。",
            f"技术评分 {score:.2f}，评级 {rating}。",
            volume_price,
        ]
        return TechnicalOutput(
            trend=trend,
            support_levels=support,
            resistance_levels=resistance,
            key_level=support[-1] if support else None,
            volume_price_relation=volume_price,
            technical_rating=rating,
            buy_zone=buy_zone,
            stop_loss=stop_loss,
            reasoning=reasoning,
            confidence=round(0.45 + min(len(enriched), 120) / 240 + score * 0.2, 2),
        )

