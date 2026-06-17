from datetime import datetime, timedelta

from data_providers.news_provider import NewsProvider
from schemas.news import NewsItem, NewsResult
from storage.db import init_db
from storage.news_repository import NewsRepository, news_content_hash
from tests.fixtures.news_samples import announcement_df_sample, news_df_sample
from data_providers.announcement_provider import _normalize_news_rows


class UnavailableAnnouncements:
    def fetch_stock_announcements(self, stock_code, stock_name=None, limit=20):
        return NewsResult(source="ann", data_status="unavailable", message="ann down")


class UnavailableNews:
    def fetch_stock_news(self, stock_code, stock_name=None, limit=20):
        return NewsResult(source="news", data_status="unavailable", message="news down")


class RealAnnouncements:
    def fetch_stock_announcements(self, stock_code, stock_name=None, limit=20):
        items = _normalize_news_rows(announcement_df_sample(), stock_code, stock_name, "ann", True, limit)
        return NewsResult(items=items, source="ann", data_status="real", raw_columns=list(announcement_df_sample().columns))


class RealNews:
    def fetch_stock_news(self, stock_code, stock_name=None, limit=20):
        items = _normalize_news_rows(news_df_sample(), stock_code, stock_name, "news", False, limit)
        return NewsResult(items=items, source="news", data_status="real", raw_columns=list(news_df_sample().columns))


class IrrelevantNews:
    def fetch_stock_news(self, stock_code, stock_name=None, limit=20):
        item = NewsItem(title="无关公司发布行业动态", source="news", stock_code=None)
        return NewsResult(items=[item], source="news", data_status="real")


def test_news_hash_stable():
    item = NewsItem(title="测试公告", source="source", publish_time=datetime(2024, 1, 1), stock_code="300442")
    assert news_content_hash(item) == news_content_hash(item)


def test_real_provider_failure_uses_cache(tmp_path):
    db_path = tmp_path / "test.db"
    init_db(db_path)
    repo = NewsRepository(db_path)
    repo.save_news_items([NewsItem(title="回购公告", source="ak", stock_code="300442", publish_time=datetime.now())])
    provider = NewsProvider(UnavailableAnnouncements(), UnavailableNews(), repo, use_mock_news=False)
    result = provider.fetch("300442", force_refresh=True)
    assert result.data_status == "cache"
    assert result.using_cache


def test_no_real_data_without_cache_is_unavailable(tmp_path):
    db_path = tmp_path / "test.db"
    init_db(db_path)
    provider = NewsProvider(UnavailableAnnouncements(), UnavailableNews(), NewsRepository(db_path), use_mock_news=False)
    result = provider.fetch("300442", force_refresh=True)
    assert result.data_status == "unavailable"


def test_mock_disabled_does_not_return_mock(tmp_path):
    db_path = tmp_path / "test.db"
    init_db(db_path)
    provider = NewsProvider(UnavailableAnnouncements(), UnavailableNews(), NewsRepository(db_path), use_mock_news=False)
    assert provider.fetch("300442", force_refresh=True).data_status != "mock"


def test_mock_enabled_can_return_mock(tmp_path):
    db_path = tmp_path / "test.db"
    init_db(db_path)
    provider = NewsProvider(UnavailableAnnouncements(), UnavailableNews(), NewsRepository(db_path), use_mock_news=True)
    result = provider.fetch("300442", force_refresh=True)
    assert result.data_status == "mock"


def test_stale_cache_falls_back_to_cache_when_real_fails(tmp_path):
    db_path = tmp_path / "test.db"
    init_db(db_path)
    repo = NewsRepository(db_path)
    old = NewsItem(
        title="旧公告",
        source="ak",
        stock_code="300442",
        publish_time=datetime.now() - timedelta(days=2),
        updated_at=datetime.now() - timedelta(days=2),
    )
    repo.save_news_items([old])
    provider = NewsProvider(UnavailableAnnouncements(), UnavailableNews(), repo, use_mock_news=False)
    assert provider.fetch("300442", force_refresh=True).data_status == "cache"


def test_provider_filters_irrelevant_plain_news(tmp_path):
    db_path = tmp_path / "test.db"
    init_db(db_path)
    provider = NewsProvider(RealAnnouncements(), RealNews(), NewsRepository(db_path), use_mock_news=False)
    result = provider.fetch("300442", "润泽科技", force_refresh=True)
    assert all("无关公司" not in item.title for item in result.items)
    assert result.diagnostics["raw_count"] > len(result.items)


def test_raw_items_filtered_empty_message(tmp_path):
    db_path = tmp_path / "test.db"
    init_db(db_path)
    provider = NewsProvider(UnavailableAnnouncements(), IrrelevantNews(), NewsRepository(db_path), use_mock_news=False)
    result = provider.fetch("300442", "润泽科技", force_refresh=True)
    assert result.data_status == "real"
    assert result.items == []
    assert "raw items found but none passed relevance filter" in result.message


def test_cache_read_is_sorted(tmp_path):
    db_path = tmp_path / "test.db"
    init_db(db_path)
    repo = NewsRepository(db_path)
    repo.save_news_items(
        [
            NewsItem(title="新闻", source="ak", stock_code="300442", publish_time=datetime(2024, 1, 3)),
            NewsItem(title="公告", source="ak", stock_code="300442", is_announcement=True, publish_time=datetime(2024, 1, 1)),
        ]
    )
    result = repo.get_recent_news("300442", days=3650)
    assert result.items[0].is_announcement


def test_duplicate_item_not_written_twice(tmp_path):
    db_path = tmp_path / "test.db"
    init_db(db_path)
    repo = NewsRepository(db_path)
    item = NewsItem(title="润泽科技公告", source="ak", stock_code="300442", url="https://example.com/a")
    assert repo.save_news_items([item]) == 1
    assert repo.save_news_items([item]) == 0


def test_save_cache_false_does_not_write(tmp_path):
    db_path = tmp_path / "test.db"
    init_db(db_path)
    repo = NewsRepository(db_path)
    provider = NewsProvider(RealAnnouncements(), RealNews(), repo, use_mock_news=False)
    result = provider.fetch("300442", "润泽科技", force_refresh=True, save_cache=False)
    assert result.data_status == "real"
    assert repo.get_news_stats("300442")["total_count"] == 0
