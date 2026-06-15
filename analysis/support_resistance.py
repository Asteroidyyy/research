import pandas as pd


def _round_levels(levels: list[float]) -> list[float]:
    unique = sorted({round(float(x), 2) for x in levels if pd.notna(x) and x > 0})
    return unique


def calculate_support_resistance(df: pd.DataFrame) -> tuple[list[float], list[float]]:
    if df is None or df.empty or len(df) < 5:
        return [], []

    recent = df.sort_values("trade_date").tail(min(len(df), 60))
    latest_close = float(recent.iloc[-1]["close"])
    lows = [
        recent["low"].tail(20).min(),
        recent["low"].tail(60).min(),
        recent["close"].tail(20).quantile(0.25),
    ]
    highs = [
        recent["high"].tail(20).max(),
        recent["high"].tail(60).max(),
        recent["close"].tail(20).quantile(0.75),
    ]
    supports = _round_levels([x for x in lows if x <= latest_close * 1.03])
    resistances = _round_levels([x for x in highs if x >= latest_close * 0.97])
    return supports[-3:], resistances[:3]

