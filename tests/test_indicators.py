import pandas as pd
from analysis.indicators import add_basic_indicators, add_moving_averages, add_macd, add_rsi


def sample_df(size: int = 80) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "trade_date": pd.date_range("2024-01-01", periods=size).strftime("%Y-%m-%d"),
            "open": range(1, size + 1),
            "high": range(2, size + 2),
            "low": range(0, size),
            "close": range(1, size + 1),
            "volume": [1000] * size,
        }
    )


def test_ma_calculation():
    df = add_moving_averages(sample_df(10))
    assert df.loc[4, "ma5"] == 3
    assert df.loc[9, "ma10"] == 5.5


def test_rsi_calculation():
    df = add_rsi(sample_df(20))
    assert "rsi" in df.columns
    assert df["rsi"].between(0, 100).all()


def test_macd_output_fields():
    df = add_macd(sample_df(40))
    assert {"macd_diff", "macd_dea", "macd"}.issubset(df.columns)


def test_basic_indicator_fields():
    df = add_basic_indicators(sample_df(80))
    assert {
        "high_20",
        "low_20",
        "high_60",
        "low_60",
        "volume_mean_20",
        "atr14",
        "close_to_ma20_pct",
        "recent_5d_return",
        "recent_20d_return",
        "volatility_20d",
    }.issubset(df.columns)
