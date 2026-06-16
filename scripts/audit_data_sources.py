import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from data_providers.market_data_provider import MarketDataProvider
from data_providers.watchlist import get_watchlist_indices, get_watchlist_stocks
from storage.news_repository import NewsRepository


def main() -> None:
    parser = argparse.ArgumentParser(description="审计行情、指数和新闻/公告缓存状态。")
    parser.add_argument("--stock", help="只检查指定股票代码")
    args = parser.parse_args()

    market = MarketDataProvider()
    news_repo = NewsRepository()
    rows: list[dict[str, str]] = []

    stocks = [item for item in get_watchlist_stocks() if not args.stock or item["code"] == args.stock]
    for item in stocks:
        result = market.get_stock_daily(item["code"], item.get("name"), force_refresh=False)
        rows.append(_market_row(item["code"], item.get("name", ""), "stock_daily", result))
        news = news_repo.get_recent_news(item["code"], days=30)
        rows.append(
            {
                "symbol": item["code"],
                "name": item.get("name", ""),
                "data_type": "news",
                "latest": _latest_publish_time(news),
                "updated_at": news.updated_at.isoformat(timespec="seconds") if news.updated_at else "未知",
                "source": news.source,
                "status": "cache" if news.items else "missing",
                "message": news.message,
            }
        )

    if not args.stock:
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


def _print_rows(rows: list[dict[str, str]]) -> None:
    headers = ["symbol", "name", "data_type", "latest", "updated_at", "source", "status", "message"]
    print("\t".join(headers))
    for row in rows:
        print("\t".join(str(row.get(header, "")).replace("\t", " ") for header in headers))


if __name__ == "__main__":
    main()
