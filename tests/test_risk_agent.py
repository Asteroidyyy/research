from agents.risk_agent import RiskAgent
from schemas.agent_outputs import IndexOutput, NewsOutput, PositionPlan, RiskOutput, SellPlan, StrategyOutput, TechnicalOutput


def base_strategy(decision: str = "conditional_buy") -> StrategyOutput:
    return StrategyOutput(
        decision=decision,
        position_plan=PositionPlan(initial_position="试仓 10%-20%", max_position="不超过 30%"),
        sell_plan=SellPlan(stop_loss=10.0),
    )


def test_mock_news_adds_risk_flag():
    risk = RiskAgent().check(
        TechnicalOutput(trend="震荡偏强", technical_rating="neutral_bullish", stop_loss=10.0),
        IndexOutput(risk_level="low"),
        NewsOutput(data_status="mock"),
        base_strategy(),
    )
    assert "新闻模块尚未接入真实数据" in " ".join(risk.risk_flags)


def test_bearish_technical_is_not_aggressive_buy():
    risk = RiskAgent().check(
        TechnicalOutput(trend="下跌", technical_rating="bearish", stop_loss=10.0),
        IndexOutput(risk_level="low"),
        NewsOutput(data_status="real"),
        base_strategy(),
    )
    assert risk.revised_decision != "conditional_buy"


def test_data_insufficient_revises_decision_defensively():
    risk: RiskOutput = RiskAgent().check(
        TechnicalOutput(trend="数据不足"),
        IndexOutput(risk_level="high"),
        NewsOutput(data_status="unavailable"),
        base_strategy("data_insufficient"),
    )
    assert risk.revised_decision in {"data_insufficient", "avoid", "wait"}
