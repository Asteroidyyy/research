from datetime import datetime, timedelta

from data_providers.news_provider import NewsProvider
from schemas.news import NewsItem, NewsResult
from storage.db import init_db
from storage.news_repository import NewsRepository, news_content_hash


class UnavailableAnnouncements:
    def fetch_stock_announcements(self, stock_code, stock_name=None, limit=20):
        return NewsResult(source="ann", data_status="unavailable", message="ann down")


class UnavailableNews:
    def fetch_stock_news(self, stock_code, stock_name=None, limit=20):
        return NewsResult(source="news", data_status="unavailable", message="news down")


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
