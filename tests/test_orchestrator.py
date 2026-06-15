from agents.orchestrator import OrchestratorAgent


def test_parse_stock_code():
    intent = OrchestratorAgent().parse("分析 300442 的技术面")
    assert intent.status == "ok"
    assert intent.stock_code == "300442"


def test_parse_stock_name():
    intent = OrchestratorAgent().parse("分析润泽科技，明天低开能不能低吸？")
    assert intent.status == "ok"
    assert intent.stock_code == "300442"
    assert intent.stock_name == "润泽科技"


def test_parse_unrecognized_stock():
    intent = OrchestratorAgent().parse("分析未知股票")
    assert intent.status == "unrecognized_stock"
    assert "无法识别股票" in intent.message

