import pandas as pd
from analysis.support_resistance import calculate_support_resistance


def test_support_resistance_returns_lists():
    df = pd.DataFrame(
        {
            "trade_date": pd.date_range("2024-01-01", periods=30).strftime("%Y-%m-%d"),
            "high": [10 + i * 0.1 for i in range(30)],
            "low": [8 + i * 0.1 for i in range(30)],
            "close": [9 + i * 0.1 for i in range(30)],
        }
    )
    support, resistance = calculate_support_resistance(df)
    assert isinstance(support, list)
    assert isinstance(resistance, list)


def test_support_resistance_handles_insufficient_data():
    support, resistance = calculate_support_resistance(pd.DataFrame())
    assert support == []
    assert resistance == []

