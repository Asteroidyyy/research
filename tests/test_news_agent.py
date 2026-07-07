from datetime import datetime

from agents.news_agent import NewsAgent
from schemas.news import NewsItem, NewsResult


def analyze_titles(titles):
    return NewsAgent().analyze(
        NewsResult(
            items=[NewsItem(title=title, source="ak", publish_time=datetime.now(), stock_code="300442") for title in titles],
            source="ak",
            data_status="real",
        )
    )


def test_news_agent_identifies_reduction_and_unlock_as_risk():
    output = analyze_titles(["控股股东减持计划公告", "限售股解禁提示"])
    assert output.sentiment == "negative"
    assert output.risk_events
    assert output.impact_score >= 4


def test_news_agent_identifies_buyback_order_contract_positive():
    output = analyze_titles(["公司发布回购方案", "重大订单合同公告"])
    assert output.sentiment == "positive"
    assert output.important_events


def test_news_agent_identifies_neutral_events():
    output = analyze_titles(["投资者关系调研记录", "年度股东大会通知"])
    assert output.sentiment == "neutral"


def test_news_agent_unavailable_confidence_low():
    output = NewsAgent().analyze(NewsResult(source="news", data_status="unavailable"))
    assert output.confidence == 0.0
    assert "新闻源不可用" in output.trading_implication


def test_news_agent_real_empty_message_is_distinct():
    output = NewsAgent().analyze(NewsResult(source="news", data_status="real", diagnostics={"real_empty": True}))
    assert "真实新闻/公告源返回为空" in output.trading_implication
    assert output.important_events == []


def test_news_agent_stale_message_is_distinct():
    output = NewsAgent().analyze(NewsResult(source="news", data_status="real", diagnostics={"real_empty": True, "stale_filtered_count": 1}))
    assert "发布时间较早" in output.trading_implication
    assert "真实新闻/公告源返回为空" not in output.trading_implication


def test_news_agent_cache_fallback_message_is_distinct():
    output = NewsAgent().analyze(
        NewsResult(
            items=[NewsItem(title="缓存回购公告", source="ak", publish_time=datetime.now(), stock_code="300442")],
            source="sqlite_news_cache",
            data_status="cache",
            using_cache=True,
            diagnostics={"fallback": "real_empty_cache_fallback"},
        )
    )
    assert "真实新闻/公告源返回为空" in output.trading_implication
