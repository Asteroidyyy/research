import pandas as pd
from analysis.indicators import add_basic_indicators
from analysis.scoring import technical_score
from analysis.support_resistance import calculate_support_resistance
from schemas.agent_outputs import TechnicalOutput


class TechnicalAgent:
    def analyze(self, df: pd.DataFrame, period: str = "短线") -> TechnicalOutput:
        if df is None or df.empty or len(df) < 20:
            return TechnicalOutput(period=period, reasoning=["个股日 K 数据不足 20 条，无法形成有效技术判断。"])

        enriched = add_basic_indicators(df)
        latest = enriched.iloc[-1]
        score = technical_score(enriched)
        support, resistance = calculate_support_resistance(enriched)
        close = float(latest["close"])
        ma20 = latest.get("ma20")
        ma60 = latest.get("ma60")
        atr14 = _clean_float(latest.get("atr14"))
        close_to_ma20_pct = _clean_float(latest.get("close_to_ma20_pct"))
        recent_5d_return = _clean_float(latest.get("recent_5d_return"))
        recent_20d_return = _clean_float(latest.get("recent_20d_return"))
        volatility_20d = _clean_float(latest.get("volatility_20d"))
        latest_trade_date = str(latest.get("trade_date", ""))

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
        if period == "中线" and pd.notna(ma60) and close < ma60:
            trend = "中线转弱" if rating != "bearish" else trend
            rating = "neutral_bearish" if rating != "bearish" else "bearish"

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

        ma20_value = float(ma20) if pd.notna(ma20) else None
        anchor_candidates = [level for level in support if level <= close]
        if ma20_value and ma20_value <= close * 1.03:
            anchor_candidates.append(ma20_value)
        anchor = max(anchor_candidates) if anchor_candidates else None
        atr_buffer = atr14 if atr14 else close * 0.03

        if period == "中线":
            ma60_value = float(ma60) if pd.notna(ma60) else None
            if ma60_value and ma60_value <= close * 1.08:
                anchor_candidates.append(ma60_value)
                anchor = max(level for level in anchor_candidates if level <= close * 1.03) if anchor_candidates else anchor
            stop_multiplier = 1.8
            zone_multiplier = 0.5
            period_note = "中线模式更关注 MA20/MA60、20 日收益和 60 日压力，止损缓冲更宽。"
        else:
            stop_multiplier = 1.0
            zone_multiplier = 0.25
            period_note = "短线模式更关注 MA5/MA10/MA20、RSI、ATR、5 日收益和波动率，止损更紧。"

        if anchor:
            buy_zone = [round(max(anchor - atr_buffer * zone_multiplier, 0), 2), round(min(close, anchor + atr_buffer * zone_multiplier), 2)]
            stop_loss = round(max(anchor - atr_buffer * stop_multiplier, 0), 2)
        else:
            buy_zone = []
            fallback_multiplier = 2.0 if period == "中线" else 1.2
            stop_loss = round(close - atr_buffer * fallback_multiplier, 2)

        targets = resistance[:]
        high_20 = _clean_float(latest.get("high_20"))
        high_60 = _clean_float(latest.get("high_60"))
        target_levels = (high_20, high_60) if period == "中线" else (high_20,)
        for level in target_levels:
            if level and level >= close * 0.97:
                targets.append(level)
        resistance = sorted({round(float(x), 2) for x in targets})[:3]

        ma_summary = _ma_summary(latest)
        reasoning = [
            f"最新交易日 {latest_trade_date}，收盘价 {close:.2f}；{ma_summary}",
            f"技术评分 {score:.2f}，评级 {rating}。",
            volume_price,
            period_note,
            f"买入区间基于近端支撑位、均线与 ATR14 缓冲生成；止损位按周期调整 ATR 缓冲。",
            f"目标位参考近端压力位及 {'60' if period == '中线' else '20'} 日高点。",
        ]
        confidence = 0.45 + min(len(enriched), 120) / 240 + score * 0.2
        if atr14 is None or ma20_value is None:
            confidence -= 0.15
        if period == "短线" and volatility_20d is not None and volatility_20d > 4:
            confidence -= 0.12
            reasoning.append("短线模式下 20 日波动率偏高，降低信心并要求更严格止损。")
        if period == "中线" and pd.notna(ma60) and close < ma60:
            confidence -= 0.12
            reasoning.append("中线模式下收盘价低于 MA60，评级更谨慎。")
        return TechnicalOutput(
            period=period,
            trend=trend,
            latest_close=round(close, 2),
            latest_trade_date=latest_trade_date,
            ma_summary=ma_summary,
            atr14=round(atr14, 2) if atr14 is not None else None,
            close_to_ma20_pct=round(close_to_ma20_pct, 2) if close_to_ma20_pct is not None else None,
            recent_5d_return=round(recent_5d_return, 2) if recent_5d_return is not None else None,
            recent_20d_return=round(recent_20d_return, 2) if recent_20d_return is not None else None,
            volatility_20d=round(volatility_20d, 2) if volatility_20d is not None else None,
            support_levels=support,
            resistance_levels=resistance,
            key_level=support[-1] if support else None,
            volume_price_relation=volume_price,
            technical_rating=rating,
            buy_zone=buy_zone,
            stop_loss=stop_loss,
            reasoning=reasoning,
            period_note=period_note,
            confidence=round(max(confidence, 0.0), 2),
        )


def _clean_float(value) -> float | None:
    if value is None or pd.isna(value):
        return None
    return float(value)


def _ma_summary(latest) -> str:
    parts = []
    for col in ("ma5", "ma10", "ma20", "ma60"):
        value = latest.get(col)
        if pd.notna(value):
            parts.append(f"{col.upper()} {float(value):.2f}")
    return "均线：" + "，".join(parts) if parts else "均线数据不足。"
