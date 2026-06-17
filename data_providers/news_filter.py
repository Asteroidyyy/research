import re
from datetime import datetime

from schemas.news import NewsItem


def normalize_text(text: str) -> str:
    return re.sub(r"\s+", "", (text or "").lower())


def is_relevant_to_stock(item: NewsItem, stock_code: str, stock_name: str | None) -> bool:
    if item.is_announcement and item.stock_code == stock_code:
        return True
    if item.stock_code and item.stock_code == stock_code:
        return True

    text = normalize_text(f"{item.title} {item.summary or ''}")
    if stock_code and stock_code in text:
        return True
    if stock_name and normalize_text(stock_name) in text:
        return True
    return False


def filter_relevant_news(items: list[NewsItem], stock_code: str, stock_name: str | None) -> list[NewsItem]:
    return [item for item in items if is_relevant_to_stock(item, stock_code, stock_name)]


def sort_news_items(items: list[NewsItem]) -> list[NewsItem]:
    return sorted(items, key=_sort_key)


def _sort_key(item: NewsItem):
    event_time = item.publish_time or item.updated_at
    timestamp = event_time.timestamp() if isinstance(event_time, datetime) else 0
    missing_publish = 1 if item.publish_time is None else 0
    return (0 if item.is_announcement else 1, missing_publish, -timestamp)
