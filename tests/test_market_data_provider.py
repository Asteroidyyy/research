import pandas as pd

from agents.workflow import AnalysisWorkflow
from data_providers.market_data_provider import MarketDataProvider
from schemas.market import DataStatus
from schemas.news import NewsResult
from storage.db import init_db


class SuccessfulAkshare:
    source = "test_source"

    def __init__(self):
        self.calls = 0

    def fetch_stock_daily(self, symbol):
        self.calls += 1
        return sample_df()

    def fetch_index_daily(self, symbol):
        self.calls += 1
        return sample_df()


class FailingAkshare:
    source = "test_source"

    def __init__(self):
        self.calls = 0

    def fetch_stock_daily(self, symbol):
        self.calls += 1
        raise RuntimeError("network down")

    def fetch_index_daily(self, symbol):
        self.calls += 1
        raise RuntimeError("network down")


def sample_df(size=30):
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


def test_provider_success_returns_fresh_and_writes_cache(tmp_path):
    db_path = tmp_path / "test.db"
    init_db(db_path)
    akshare = SuccessfulAkshare()
    provider = MarketDataProvider(akshare, db_path)
    result = provider.get_stock_daily("300442", "润泽科技", force_refresh=True)
    assert result.status.data_status == "fresh"
    assert len(result.data) == 30
    cached = provider.get_stock_daily("300442", "润泽科技", force_refresh=False)
    assert cached.data.empty is False


def test_provider_failure_uses_cache(tmp_path):
    db_path = tmp_path / "test.db"
    init_db(db_path)
    MarketDataProvider(SuccessfulAkshare(), db_path).get_stock_daily("300442", "润泽科技", force_refresh=True)
    result = MarketDataProvider(FailingAkshare(), db_path).get_stock_daily("300442", "润泽科技", force_refresh=True)
    assert result.status.data_status == "cache"
    assert result.status.using_cache


def test_provider_failure_without_cache_is_insufficient(tmp_path):
    db_path = tmp_path / "test.db"
    init_db(db_path)
    result = MarketDataProvider(FailingAkshare(), db_path).get_stock_daily("300442", "润泽科技", force_refresh=True)
    assert result.status.data_status == "insufficient"


def test_force_refresh_calls_provider(tmp_path):
    db_path = tmp_path / "test.db"
    init_db(db_path)
    akshare = SuccessfulAkshare()
    provider = MarketDataProvider(akshare, db_path)
    provider.get_stock_daily("300442", "润泽科技", force_refresh=True)
    provider.get_stock_daily("300442", "润泽科技", force_refresh=True)
    assert akshare.calls == 2


def test_weekend_cache_logic_does_not_error(tmp_path):
    db_path = tmp_path / "test.db"
    init_db(db_path)
    provider = MarketDataProvider(SuccessfulAkshare(), db_path)
    result = provider.get_stock_daily("300442", "润泽科技", force_refresh=True)
    assert result.status.daily_bar_note


def test_selected_index_fallback(monkeypatch):
    class FakeStatus:
        def __init__(self, data_status):
            self.value = DataStatus(source="fake", data_status=data_status)

    class FakeMarket:
        def get_stock_daily(self, *args, **kwargs):
            return type("Result", (), {"data": sample_df(), "status": FakeStatus("fresh").value})()

        def get_index_daily(self, symbol, name, force_refresh=False):
            status = FakeStatus("insufficient" if symbol == "399006" else "fresh").value
            data = pd.DataFrame() if symbol == "399006" else sample_df()
            return type("Result", (), {"data": data, "status": status})()

    class FakeNewsProvider:
        def fetch(self, stock_code, stock_name=None, force_refresh=False):
            return NewsResult(source="fake_news", data_status="unavailable")

    workflow = AnalysisWorkflow()
    workflow.market = FakeMarket()
    workflow.news_provider = FakeNewsProvider()
    monkeypatch.setattr(workflow.report_repo, "save", lambda report: 1)
    report, error, _ = workflow.run("分析润泽科技")
    assert error is None
    assert report.intent.selected_index_code == "000001"
