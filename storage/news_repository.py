import hashlib
from datetime import datetime, timedelta
from pathlib import Path

from analysis.news_classifier import classify_news_item, classify_news_items
from config import NEWS_CACHE_DAYS
from schemas.news import NewsItem, NewsResult
from data_providers.news_filter import sort_news_items
from storage.db import get_connection


class NewsRepository:
    def __init__(self, db_path: Path | None = None):
        self.db_path = db_path

    def save_news_items(self, items: list[NewsItem]) -> int:
        saved = 0
        classified_items = classify_news_items(items)
        with self._connection() as conn:
            for item in classified_items:
                content_hash = news_content_hash(item)
                cur = conn.execute(
                    """
                    INSERT OR IGNORE INTO news_items
                    (stock_code, stock_name, title, url, source, publish_time, summary, event_type,
                     sentiment, impact_score, is_announcement, updated_at, content_hash)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        item.stock_code,
                        item.stock_name,
                        item.title,
                        item.url,
                        item.source,
                        _time(item.publish_time),
                        item.summary,
                        item.event_type,
                        item.sentiment,
                        item.impact_score,
                        1 if item.is_announcement else 0,
                        _time(item.updated_at) or datetime.now().isoformat(timespec="seconds"),
                        content_hash,
                    ),
                )
                saved += cur.rowcount
        return saved

    def get_recent_news(self, stock_code: str, days: int = NEWS_CACHE_DAYS, include_announcements: bool = True) -> NewsResult:
        items = self.get_recent_news_items(stock_code, days, include_announcements, limit=100)
        updated_at = max((item.updated_at for item in items), default=None)
        return NewsResult(
            items=items,
            source="sqlite_news_cache",
            updated_at=updated_at,
            data_status="cache" if items else "unavailable",
            using_cache=bool(items),
            message="loaded from news cache" if items else "no cached news found",
        )

    def get_recent_news_items(
        self,
        stock_code: str,
        days: int = NEWS_CACHE_DAYS,
        include_announcements: bool = True,
        only_announcements: bool = False,
        only_risk_events: bool = False,
        limit: int = 20,
    ) -> list[NewsItem]:
        since = datetime.now() - timedelta(days=days)
        query = """
            SELECT * FROM news_items
            WHERE stock_code = ?
        """
        params: list = [stock_code]
        if only_announcements:
            query += " AND is_announcement = 1"
        elif not include_announcements:
            query += " AND is_announcement = 0"
        if only_risk_events:
            query += " AND sentiment = 'negative'"
        query += " ORDER BY is_announcement DESC, COALESCE(NULLIF(publish_time, ''), updated_at) DESC"

        with self._connection() as conn:
            rows = conn.execute(query, params).fetchall()
        items = [_row_to_item(row) for row in rows]
        recent_items = [item for item in items if _effective_time(item) and _effective_time(item) >= since]
        return sort_news_items(recent_items)[:limit]

    def get_news_stats(self, stock_code: str) -> dict:
        all_items = self.get_recent_news_items(stock_code, days=3650, limit=10000)
        last_7 = datetime.now() - timedelta(days=7)
        last_30 = datetime.now() - timedelta(days=30)
        source_counts: dict[str, int] = {}
        for item in all_items:
            source_counts[item.source] = source_counts.get(item.source, 0) + 1
        latest_publish_time = max((item.publish_time or item.updated_at for item in all_items), default=None)
        latest_announcement_time = max(
            (item.publish_time or item.updated_at for item in all_items if item.is_announcement),
            default=None,
        )
        return {
            "total_count": len(all_items),
            "news_count_7d": sum(1 for item in all_items if not item.is_announcement and (item.publish_time or item.updated_at) >= last_7),
            "announcement_count_30d": sum(1 for item in all_items if item.is_announcement and (item.publish_time or item.updated_at) >= last_30),
            "latest_publish_time": latest_publish_time,
            "latest_announcement_time": latest_announcement_time,
            "source_counts": source_counts,
            "risk_event_count": sum(1 for item in all_items if item.sentiment == "negative"),
            "positive_event_count": sum(1 for item in all_items if item.sentiment == "positive"),
            "neutral_event_count": sum(1 for item in all_items if item.sentiment == "neutral"),
        }

    def _connection(self):
        return get_connection(self.db_path) if self.db_path else get_connection()


def news_content_hash(item: NewsItem) -> str:
    if item.url:
        base = f"{item.stock_code or ''}|{item.url}|{item.source}"
    else:
        publish_time = _time(item.publish_time) or ""
        base = f"{item.stock_code or ''}|{item.title}|{publish_time}|{item.source}"
    return hashlib.sha256(base.encode("utf-8")).hexdigest()


def deduplicate_news_items(items: list[NewsItem]) -> list[NewsItem]:
    seen: set[str] = set()
    unique: list[NewsItem] = []
    for item in items:
        key = news_content_hash(item)
        if key in seen:
            continue
        seen.add(key)
        unique.append(item)
    return unique


def _row_to_item(row) -> NewsItem:
    item = NewsItem(
        title=row["title"],
        url=row["url"],
        source=row["source"],
        publish_time=_parse_time(row["publish_time"]),
        summary=row["summary"],
        stock_code=row["stock_code"],
        stock_name=row["stock_name"],
        event_type=row["event_type"],
        sentiment=row["sentiment"] or "unknown",
        impact_score=int(row["impact_score"] or 0),
        is_announcement=bool(row["is_announcement"]),
        updated_at=_parse_time(row["updated_at"]) or datetime.now(),
    )
    if not item.event_type or item.sentiment == "unknown" or not item.impact_score:
        return classify_news_item(item)
    return item


def _time(value: datetime | None) -> str | None:
    return value.isoformat(timespec="seconds") if value else None


def _parse_time(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


def _effective_time(item: NewsItem) -> datetime | None:
    return item.publish_time or item.updated_at
