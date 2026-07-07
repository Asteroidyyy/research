import pandas as pd

from data_providers.announcement_provider import AnnouncementProvider
from data_providers.real_news_provider import RealNewsProvider
from tests.fixtures.news_samples import announcement_df_sample, bad_schema_sample, news_df_sample


class FakeAk:
    def __init__(self, first, second):
        self.first = first
        self.second = second

    def stock_notice_report(self, symbol):
        return _value(self.first)

    def stock_zh_a_disclosure_report_cninfo(self, symbol):
        return _value(self.second)

    def stock_news_em(self, symbol):
        return _value(self.first)

    def stock_individual_info_em(self, symbol):
        return _value(self.second)


class FakeAnnouncementProvider(AnnouncementProvider):
    def __init__(self, ak):
        self.ak = ak

    def _ak(self):
        return self.ak


class FakeRealNewsProvider(RealNewsProvider):
    def __init__(self, ak):
        self.ak = ak

    def _ak(self):
        return self.ak


def _value(value):
    if isinstance(value, Exception):
        raise value
    return value


def test_announcement_fallback_uses_second_interface_after_empty_dataframe():
    result = FakeAnnouncementProvider(FakeAk(pd.DataFrame(), announcement_df_sample())).fetch_stock_announcements("300442", "润泽科技")
    assert result.data_status == "real"
    assert result.source == "akshare:stock_zh_a_disclosure_report_cninfo"
    assert result.items
    assert result.provider_errors


def test_news_fallback_uses_second_interface_after_bad_schema():
    result = FakeRealNewsProvider(FakeAk(bad_schema_sample(), news_df_sample())).fetch_stock_news("300442", "润泽科技")
    assert result.data_status == "real"
    assert result.source == "akshare:stock_individual_info_em"
    assert result.items
    assert result.provider_errors


def test_fallback_uses_second_interface_after_missing_publish_time():
    no_date = pd.DataFrame([{"新闻标题": "润泽科技签订重大订单合同"}])
    result = FakeRealNewsProvider(FakeAk(no_date, news_df_sample())).fetch_stock_news("300442", "润泽科技")
    assert result.data_status == "real"
    assert result.source == "akshare:stock_individual_info_em"
    assert result.items


def test_all_interfaces_empty_or_unparsable_returns_clear_empty_result():
    result = FakeAnnouncementProvider(FakeAk(pd.DataFrame(), bad_schema_sample())).fetch_stock_announcements("300442", "润泽科技")
    assert result.data_status == "real"
    assert result.items == []
    assert "no valid announcements found" in result.message
    assert result.provider_errors


def test_fallback_succeeds_after_first_interface_exception():
    result = FakeRealNewsProvider(FakeAk(RuntimeError("network down"), news_df_sample())).fetch_stock_news("300442", "润泽科技")
    assert result.data_status == "real"
    assert result.source == "akshare:stock_individual_info_em"
    assert result.items
    assert any("network down" in error for error in result.provider_errors)
