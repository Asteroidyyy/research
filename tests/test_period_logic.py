import pandas as pd

from agents.strategy_agent import StrategyAgent
from agents.technical_agent import TechnicalAgent
from schemas.agent_outputs import IndexOutput, NewsOutput


def sample_df(size: int = 80, start: float = 10, step: float = 0.2, volatility: bool = False) -> pd.DataFrame:
    close = [start + i * step for i in range(size)]
    if volatility:
        close = [value + ((-1) ** i) * 2 for i, value in enumerate(close)]
    return pd.DataFrame(
        {
            "trade_date": pd.date_range("2024-01-01", periods=size).strftime("%Y-%m-%d"),
            "open": close,
            "high": [value + 1 for value in close],
            "low": [max(value - 1, 0.1) for value in close],
            "close": close,
            "volume": [1000] * size,
        }
    )


def test_short_and_mid_period_stop_loss_differs():
    df = sample_df()
    short = TechnicalAgent().analyze(df, "短线")
    mid = TechnicalAgent().analyze(df, "中线")
    assert short.stop_loss != mid.stop_loss
    assert short.buy_zone != mid.buy_zone


def test_mid_period_below_ma60_is_more_cautious():
    df = sample_df(step=0.2)
    df.loc[df.index[-10:], "close"] = 5
    df.loc[df.index[-10:], "high"] = 6
    df.loc[df.index[-10:], "low"] = 4
    mid = TechnicalAgent().analyze(df, "中线")
    assert mid.technical_rating in {"neutral_bearish", "bearish"}
    assert "MA60" in " ".join(mid.reasoning)


def test_short_high_volatility_lowers_confidence():
    calm = TechnicalAgent().analyze(sample_df(), "短线")
    volatile = TechnicalAgent().analyze(sample_df(volatility=True), "短线")
    assert volatile.confidence < calm.confidence


def test_strategy_period_changes_position_text():
    technical = TechnicalAgent().analyze(sample_df(), "短线")
    index = IndexOutput(risk_level="low", confidence=0.8)
    news = NewsOutput(data_status="real", confidence=0.7)
    short = StrategyAgent().generate(technical, index, news, "平衡", "短线")
    mid = StrategyAgent().generate(technical, index, news, "平衡", "中线")
    assert short.period_note != mid.period_note
    assert short.position_plan.initial_position != mid.position_plan.initial_position
