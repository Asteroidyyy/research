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


def test_recent_news_uses_publish_time_before_updated_at(tmp_path):
    repo = make_repo(tmp_path)
    now = datetime.now()
    repo.save_news_items(
        [
            NewsItem(
                title="几年前公告",
                source="ak",
                stock_code="300442",
                publish_time=now - timedelta(days=1000),
                updated_at=now,
            ),
            NewsItem(
                title="近期公告",
                source="ak",
                stock_code="300442",
                publish_time=now - timedelta(days=3),
                updated_at=now - timedelta(days=3),
            ),
        ]
    )
    titles = [item.title for item in repo.get_recent_news_items("300442", days=30)]
    assert "近期公告" in titles
    assert "几年前公告" not in titles


def test_recent_news_falls_back_to_updated_at_when_publish_time_missing(tmp_path):
    repo = make_repo(tmp_path)
    now = datetime.now()
    repo.save_news_items(
        [
            NewsItem(title="无发布时间但近期更新", source="ak", stock_code="300442", updated_at=now),
            NewsItem(title="无发布时间且很旧", source="ak", stock_code="300442", updated_at=now - timedelta(days=100)),
        ]
    )
    titles = [item.title for item in repo.get_recent_news_items("300442", days=30)]
    assert "无发布时间但近期更新" in titles
    assert "无发布时间且很旧" not in titles


def test_recent_news_falls_back_to_updated_at_when_publish_time_invalid(tmp_path):
    repo = make_repo(tmp_path)
    now = datetime.now()
    with repo._connection() as conn:
        conn.execute(
            """
            INSERT INTO news_items
            (stock_code, title, source, publish_time, is_announcement, updated_at, content_hash)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            ("300442", "坏日期新闻", "ak", "not-a-date", 0, now.isoformat(timespec="seconds"), "bad-date"),
        )
    titles = [item.title for item in repo.get_recent_news_items("300442", days=30)]
    assert "坏日期新闻" in titles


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
