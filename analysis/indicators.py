import numpy as np
import pandas as pd


def add_moving_averages(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    for window in (5, 10, 20, 60):
        out[f"ma{window}"] = out["close"].rolling(window).mean()
    return out


def add_macd(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    ema12 = out["close"].ewm(span=12, adjust=False).mean()
    ema26 = out["close"].ewm(span=26, adjust=False).mean()
    out["macd_diff"] = ema12 - ema26
    out["macd_dea"] = out["macd_diff"].ewm(span=9, adjust=False).mean()
    out["macd"] = (out["macd_diff"] - out["macd_dea"]) * 2
    return out


def add_rsi(df: pd.DataFrame, window: int = 14) -> pd.DataFrame:
    out = df.copy()
    delta = out["close"].diff()
    gain = delta.clip(lower=0).rolling(window).mean()
    loss = (-delta.clip(upper=0)).rolling(window).mean()
    rs = gain / loss.replace(0, np.nan)
    out["rsi"] = 100 - (100 / (1 + rs))
    out.loc[(loss == 0) & (gain > 0), "rsi"] = 100
    out["rsi"] = out["rsi"].fillna(50)
    return out


def add_atr(df: pd.DataFrame, window: int = 14) -> pd.DataFrame:
    out = df.copy()
    prev_close = out["close"].shift(1)
    true_range = pd.concat(
        [
            out["high"] - out["low"],
            (out["high"] - prev_close).abs(),
            (out["low"] - prev_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    out["atr14"] = true_range.rolling(window).mean()
    return out


def add_return_metrics(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["daily_return"] = out["close"].pct_change()
    out["close_to_ma20_pct"] = ((out["close"] - out["ma20"]) / out["ma20"] * 100).replace([np.inf, -np.inf], np.nan)
    out["recent_5d_return"] = out["close"].pct_change(5) * 100
    out["recent_20d_return"] = out["close"].pct_change(20) * 100
    out["volatility_20d"] = out["daily_return"].rolling(20).std() * 100
    return out


def add_basic_indicators(df: pd.DataFrame) -> pd.DataFrame:
    out = df.sort_values("trade_date").reset_index(drop=True).copy()
    out = add_moving_averages(out)
    out = add_macd(out)
    out = add_rsi(out)
    out = add_atr(out)
    out["high_20"] = out["high"].rolling(20).max()
    out["low_20"] = out["low"].rolling(20).min()
    out["high_60"] = out["high"].rolling(60).max()
    out["low_60"] = out["low"].rolling(60).min()
    out["volume_mean_20"] = out["volume"].rolling(20).mean()
    out = add_return_metrics(out)
    return out
