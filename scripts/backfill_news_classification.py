import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from analysis.news_classifier import classify_news_item
from schemas.news import NewsItem
from storage.db import get_connection, init_db


def main() -> None:
    parser = argparse.ArgumentParser(description="补全 news_items 的事件分类字段。")
    parser.add_argument("--stock", help="只补全指定股票代码")
    args = parser.parse_args()

    init_db()
    rows = _load_rows(args.stock)
    updated = 0
    with get_connection() as conn:
        for row in rows:
            item = classify_news_item(_row_to_item(row))
            conn.execute(
                """
                UPDATE news_items
                SET event_type = ?, sentiment = ?, impact_score = ?
                WHERE id = ?
                """,
                (item.event_type, item.sentiment, item.impact_score, row["id"]),
            )
            updated += 1
    print(f"updated={updated}")


def _load_rows(stock_code: str | None):
    query = """
        SELECT * FROM news_items
        WHERE (event_type IS NULL OR event_type = '' OR sentiment IS NULL OR sentiment = 'unknown' OR impact_score IS NULL OR impact_score = 0)
    """
    params: list[str] = []
    if stock_code:
        query += " AND stock_code = ?"
        params.append(stock_code)
    with get_connection() as conn:
        return conn.execute(query, params).fetchall()


def _row_to_item(row) -> NewsItem:
    from datetime import datetime

    return NewsItem(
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


def _parse_time(value: str | None):
    if not value:
        return None
    from datetime import datetime

    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


if __name__ == "__main__":
    main()
