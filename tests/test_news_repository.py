from datetime import datetime, timedelta

from schemas.news import NewsItem
from storage.db import init_db
from storage.news_repository import NewsRepository


def make_repo(tmp_path):
    db_path = tmp_path / "test.db"
    init_db(db_path)
    return NewsRepository(db_path)


def test_save_news_items_deduplicates(tmp_path):
    repo = make_repo(tmp_path)
    item = NewsItem(title="润泽科技回购公告", source="ak", stock_code="300442", url="https://example.com/a")
    assert repo.save_news_items([item, item]) == 1
    assert repo.get_news_stats("300442")["total_count"] == 1


def test_get_recent_news_items_only_announcements(tmp_path):
    repo = make_repo(tmp_path)
    repo.save_news_items(
        [
            NewsItem(title="公告", source="ak", stock_code="300442", is_announcement=True),
            NewsItem(title="新闻", source="ak", stock_code="300442", is_announcement=False),
        ]
    )
    items = repo.get_recent_news_items("300442", only_announcements=True)
    assert len(items) == 1
    assert items[0].is_announcement


def test_get_recent_news_items_only_risk_events(tmp_path):
    repo = make_repo(tmp_path)
    repo.save_news_items(
        [
            NewsItem(title="减持公告", source="ak", stock_code="300442", sentiment="negative"),
            NewsItem(title="回购公告", source="ak", stock_code="300442", sentiment="positive"),
        ]
    )
    items = repo.get_recent_news_items("300442", only_risk_events=True)
    assert len(items) == 1
    assert items[0].sentiment == "negative"


def test_get_news_stats(tmp_path):
    repo = make_repo(tmp_path)
    now = datetime.now()
    repo.save_news_items(
        [
            NewsItem(title="减持公告", source="ak", stock_code="300442", is_announcement=True, sentiment="negative", publish_time=now),
            NewsItem(title="合同新闻", source="em", stock_code="300442", sentiment="positive", publish_time=now - timedelta(days=1)),
            NewsItem(title="调研新闻", source="em", stock_code="300442", sentiment="neutral", publish_time=now - timedelta(days=2)),
        ]
    )
    stats = repo.get_news_stats("300442")
    assert stats["total_count"] == 3
    assert stats["news_count_7d"] == 2
    assert stats["announcement_count_30d"] == 1
    assert stats["risk_event_count"] == 1
    assert stats["positive_event_count"] == 1
    assert stats["neutral_event_count"] == 1


def test_save_news_items_persists_classification(tmp_path):
    repo = make_repo(tmp_path)
    repo.save_news_items([NewsItem(title="控股股东减持计划公告", source="ak", stock_code="300442")])
    item = repo.get_recent_news_items("300442", days=3650)[0]
    stats = repo.get_news_stats("300442")
    assert item.event_type == "减持"
    assert item.sentiment == "negative"
    assert item.impact_score >= 4
    assert stats["risk_event_count"] == 1
