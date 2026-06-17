import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from data_providers.market_data_provider import MarketDataProvider
from data_providers.watchlist import get_watchlist_indices, get_watchlist_stocks
from data_providers.news_provider import NewsProvider
from storage.news_repository import NewsRepository


def main() -> None:
    parser = argparse.ArgumentParser(description="审计行情、指数和新闻/公告缓存状态。")
    parser.add_argument("--stock", help="只检查指定股票代码")
    parser.add_argument("--news-only", action="store_true", help="只检查新闻/公告")
    parser.add_argument("--market-only", action="store_true", help="只检查行情和指数")
    args = parser.parse_args()

    market = MarketDataProvider()
    news_provider = NewsProvider()
    news_repo = NewsRepository()
    rows: list[dict[str, str]] = []

    stocks = [item for item in get_watchlist_stocks() if not args.stock or item["code"] == args.stock]
    for item in stocks:
        if not args.news_only:
            result = market.get_stock_daily(item["code"], item.get("name"), force_refresh=False)
            rows.append(_market_row(item["code"], item.get("name", ""), "stock_daily", result))
        if not args.market_only:
            rows.append(_news_row(item["code"], item.get("name", ""), news_repo, news_provider))

    if not args.stock and not args.news_only:
        for item in get_watchlist_indices():
            result = market.get_index_daily(item["code"], item.get("name", ""), force_refresh=False)
            rows.append(_market_row(item["code"], item.get("name", ""), "index_daily", result))

    _print_rows(rows)


def _market_row(symbol: str, name: str, data_type: str, result) -> dict[str, str]:
    return {
        "symbol": symbol,
        "name": name,
        "data_type": data_type,
        "latest": result.status.latest_trade_date or "未知",
        "updated_at": result.status.updated_at.isoformat(timespec="seconds") if result.status.updated_at else "未知",
        "source": result.status.source,
        "status": result.status.data_status,
        "message": result.status.message or result.status.daily_bar_note,
    }


def _latest_publish_time(news) -> str:
    latest = max((item.publish_time or item.updated_at for item in news.items), default=None)
    return latest.isoformat(timespec="seconds") if latest else "未知"


def _news_row(symbol: str, name: str, repo: NewsRepository, provider: NewsProvider) -> dict[str, str]:
    cached = repo.get_recent_news(symbol, days=30)
    stats = repo.get_news_stats(symbol)
    result = provider.fetch(symbol, name, force_refresh=False)
    if result.data_status == "real":
        status = "fresh"
        message = "real data available"
    elif result.data_status == "cache" and cached.items:
        status = "cache_only"
        message = "cache used"
    elif result.data_status == "unavailable":
        status = "unavailable" if "provider" in result.source else "missing"
        message = result.message or "provider unavailable"
    elif result.data_status == "mock":
        status = "mock"
        message = "mock news enabled"
    else:
        status = "missing"
        message = "no recent news"

    if not stats["news_count_7d"]:
        message = f"{message}; no recent news"
    if not stats["announcement_count_30d"]:
        message = f"{message}; no recent announcements"

    return {
        "symbol": symbol,
        "name": name,
        "data_type": "news",
        "latest": _time(stats["latest_publish_time"]),
        "updated_at": cached.updated_at.isoformat(timespec="seconds") if cached.updated_at else "未知",
        "source": _source_breakdown(stats["source_counts"]),
        "status": status,
        "message": message,
        "latest_publish_time": _time(stats["latest_publish_time"]),
        "latest_announcement_time": _time(stats["latest_announcement_time"]),
        "news_count_7d": str(stats["news_count_7d"]),
        "announcement_count_30d": str(stats["announcement_count_30d"]),
    }


def _source_breakdown(source_counts: dict[str, int]) -> str:
    return ", ".join(f"{source}: {count}" for source, count in source_counts.items()) or "无"


def _time(value) -> str:
    return value.isoformat(timespec="seconds") if value else "未知"


def _print_rows(rows: list[dict[str, str]]) -> None:
    headers = [
        "symbol",
        "name",
        "data_type",
        "latest",
        "latest_publish_time",
        "latest_announcement_time",
        "updated_at",
        "source",
        "status",
        "news_count_7d",
        "announcement_count_30d",
        "message",
    ]
    print("\t".join(headers))
    for row in rows:
        print("\t".join(str(row.get(header, "")).replace("\t", " ") for header in headers))


if __name__ == "__main__":
    main()
