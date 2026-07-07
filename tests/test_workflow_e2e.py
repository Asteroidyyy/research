import json

import pandas as pd

from agents.workflow import AnalysisWorkflow
from schemas.market import DataStatus
from schemas.news import NewsResult


def sample_df(size=80):
    return pd.DataFrame(
        {
            "trade_date": pd.date_range("2024-01-01", periods=size).strftime("%Y-%m-%d"),
            "open": range(1, size + 1),
            "high": range(2, size + 2),
            "low": range(0, size),
            "close": range(1, size + 1),
            "volume": [1000] * size,
            "amount": [10000] * size,
        }
    )


class FakeMarket:
    def __init__(self, stock_status="fresh", using_cache=False, empty_stock=False):
        self.stock_status = stock_status
        self.using_cache = using_cache
        self.empty_stock = empty_stock

    def get_stock_daily(self, *args, **kwargs):
        return type(
            "Result",
            (),
            {
                "data": pd.DataFrame() if self.empty_stock else sample_df(),
                "status": DataStatus(
                    source="fake",
                    data_status=self.stock_status,
                    using_cache=self.using_cache,
                    earliest_trade_date="2024-01-01",
                    latest_trade_date="2024-03-20",
                ),
            },
        )()

    def get_index_daily(self, *args, **kwargs):
        return type(
            "Result",
            (),
            {
                "data": sample_df(),
                "status": DataStatus(source="fake", data_status="fresh", earliest_trade_date="2024-01-01", latest_trade_date="2024-03-20"),
            },
        )()


class FakeNews:
    def fetch(self, *args, **kwargs):
        return NewsResult(source="fake_news", data_status="unavailable")


class CapturingRepo:
    def __init__(self):
        self.report = None

    def save(self, report):
        self.report = report
        return 1


def make_workflow(market):
    workflow = AnalysisWorkflow()
    workflow.market = market
    workflow.news_provider = FakeNews()
    workflow.report_repo = CapturingRepo()
    return workflow


def test_workflow_code_generates_and_saves_report():
    workflow = make_workflow(FakeMarket())
    report, error, report_id = workflow.run("分析 300442", stock_code="300442")
    assert error is None
    assert report_id == 1
    assert workflow.report_repo.report is report
    assert report.agents.strategy.decision != ""


def test_workflow_name_parses_and_completes():
    report, error, _ = make_workflow(FakeMarket()).run("分析润泽科技")
    assert error is None
    assert report.intent.stock_code == "300442"


def test_workflow_cache_status_is_reported():
    report, error, _ = make_workflow(FakeMarket(stock_status="cache", using_cache=True)).run("分析 300442")
    assert error is None
    assert report.stock_data_status.using_cache
    assert "是否使用缓存：是" in report.rule_report_text


def test_workflow_insufficient_market_is_data_insufficient():
    report, error, _ = make_workflow(FakeMarket(stock_status="insufficient", empty_stock=True)).run("分析 300442")
    assert error is None
    assert report.agents.strategy.decision == "data_insufficient"
    assert report.latest_close is None


def test_unavailable_news_adds_risk_flag():
    report, _, _ = make_workflow(FakeMarket()).run("分析 300442")
    assert "消息面未验证" in " ".join(report.agents.risk.risk_flags)


def test_report_metadata_contains_agent_outputs():
    report, _, _ = make_workflow(FakeMarket()).run("分析 300442")
    metadata = report.model_dump(mode="json", exclude={"report_text"})
    assert {"technical", "index", "news", "strategy", "risk"}.issubset(metadata["agents"])
    assert metadata["data_quality"]["kline_start_date"] == "2024-01-01"
    json.dumps(metadata, ensure_ascii=False)


def test_report_includes_data_quality_summary():
    report, _, _ = make_workflow(FakeMarket(stock_status="cache", using_cache=True)).run("分析 300442")
    assert report.data_quality.stock_market_status == "cache"
    assert "K 线范围：2024-01-01 至 2024-03-20" in report.rule_report_text
    assert "个股行情使用缓存" in report.rule_report_text
