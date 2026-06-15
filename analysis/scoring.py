import pandas as pd


def technical_score(df: pd.DataFrame) -> float:
    if df is None or df.empty or len(df) < 20:
        return 0.0
    latest = df.iloc[-1]
    score = 0.0
    close = latest["close"]
    for col in ("ma5", "ma10", "ma20", "ma60"):
        if col in latest and pd.notna(latest[col]) and close > latest[col]:
            score += 1
    if latest.get("macd", 0) > 0:
        score += 1
    if 45 <= latest.get("rsi", 50) <= 70:
        score += 1
    return min(score / 6, 1.0)

