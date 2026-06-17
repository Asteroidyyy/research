from analysis.risk_profile import get_risk_profile
from agents.risk_agent import RiskAgent
from schemas.agent_outputs import IndexOutput, NewsOutput, PositionPlan, SellPlan, StrategyOutput, TechnicalOutput


def strategy(stop_loss=10.0, decision="conditional_buy") -> StrategyOutput:
    return StrategyOutput(
        decision=decision,
        position_plan=PositionPlan(initial_position="试仓 20%", max_position="不超过 60%"),
        sell_plan=SellPlan(stop_loss=stop_loss),
    )


def test_profile_caps_increase_with_preference():
    conservative = get_risk_profile("保守")
    balanced = get_risk_profile("平衡")
    aggressive = get_risk_profile("激进")
    assert conservative["max_position_cap"] == "30%"
    assert balanced["max_position_cap"] == "40%-50%"
    assert aggressive["max_position_cap"] == "60%"


def test_conservative_unavailable_news_waits():
    risk = RiskAgent().check(
        TechnicalOutput(trend="上升", technical_rating="bullish"),
        IndexOutput(risk_level="low"),
        NewsOutput(data_status="unavailable"),
        strategy(),
        "保守",
    )
    assert risk.revised_decision == "wait"


def test_aggressive_data_insufficient_never_buys():
    risk = RiskAgent().check(
        TechnicalOutput(trend="数据不足"),
        IndexOutput(risk_level="low"),
        NewsOutput(data_status="real"),
        strategy(decision="data_insufficient"),
        "激进",
    )
    assert risk.revised_decision == "data_insufficient"


def test_missing_stop_loss_downgrades_plan():
    risk = RiskAgent().check(
        TechnicalOutput(trend="上升", technical_rating="bullish"),
        IndexOutput(risk_level="low"),
        NewsOutput(data_status="real"),
        strategy(stop_loss=None),
        "激进",
    )
    assert risk.revised_decision == "avoid"
    assert risk.invalid_conditions
