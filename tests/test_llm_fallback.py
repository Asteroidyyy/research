import config
from agents.report_agent import ReportAgent
from llm.schemas import LLMEnhancement, LLMResult
from schemas.agent_outputs import IndexOutput, NewsOutput, RiskOutput, StrategyOutput, TechnicalOutput
from schemas.intent import UserIntent
from schemas.market import DataStatus
from schemas.news import NewsResult


class CountingClient:
    def __init__(self, result):
        self.calls = 0
        self.result = result

    def enhance_report(self, payload):
        self.calls += 1
        return self.result


def build_report(agent):
    return agent.build(
        intent=UserIntent(query="分析 300442", stock_code="300442", period="短线", risk_preference="平衡"),
        stock_status=DataStatus(source="fake", data_status="fresh"),
        index_status=DataStatus(source="fake", data_status="fresh"),
        news_result=NewsResult(source="fake", data_status="unavailable"),
        technical=TechnicalOutput(trend="上升", latest_close=10.0, stop_loss=9.0),
        index=IndexOutput(risk_level="low"),
        news=NewsOutput(data_status="unavailable"),
        strategy=StrategyOutput(decision="conditional_buy"),
        risk=RiskOutput(risk_level="medium", revised_decision="wait"),
    )


def test_llm_disabled_does_not_call_client(monkeypatch):
    monkeypatch.setattr(config, "USE_LLM", False)
    client = CountingClient(LLMResult(enabled=True, success=True, enhancement=LLMEnhancement(report_text="llm")))
    report = build_report(ReportAgent(client))
    assert client.calls == 0
    assert report.llm_enabled is False
    assert report.report_text == report.rule_report_text


def test_llm_enabled_missing_config_falls_back(monkeypatch):
    monkeypatch.setattr(config, "USE_LLM", True)
    client = CountingClient(LLMResult(enabled=True, success=False, warning="LLM config missing"))
    report = build_report(ReportAgent(client))
    assert client.calls == 1
    assert report.llm_enabled is True
    assert report.llm_success is False
    assert report.report_text == report.rule_report_text


def test_llm_invalid_schema_falls_back(monkeypatch):
    monkeypatch.setattr(config, "USE_LLM", True)
    client = CountingClient(LLMResult(enabled=True, success=False, warning="LLM fallback: invalid schema"))
    report = build_report(ReportAgent(client))
    assert report.llm_success is False
    assert report.report_text == report.rule_report_text


def test_llm_cannot_override_hard_fields(monkeypatch):
    monkeypatch.setattr(config, "USE_LLM", True)
    client = CountingClient(LLMResult(enabled=True, success=True, enhancement=LLMEnhancement(report_text="润色文本")))
    report = build_report(ReportAgent(client))
    assert report.report_text == "润色文本"
    assert report.agents.strategy.decision == "conditional_buy"
    assert report.agents.risk.risk_level == "medium"
