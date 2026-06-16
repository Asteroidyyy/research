import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from data_providers.market_data_provider import MarketDataProvider
from data_providers.stock_mapping import resolve_stock
from data_providers.watchlist import get_watchlist_indices, get_watchlist_stocks
from storage.db import init_db


def _print_result(symbol: str, name: str | None, result) -> None:
    status = result.status
    rows = 0 if result.data is None else len(result.data)
    updated_at = status.updated_at.isoformat(timespec="seconds") if status.updated_at else "未知"
    print(
        f"symbol={symbol} name={name or ''} status={status.data_status} "
        f"source={status.source} updated_at={updated_at} rows={rows}"
    )


def _refresh_stock(provider: MarketDataProvider, code: str, name: str | None) -> None:
    try:
        result = provider.get_stock_daily(code, name, force_refresh=True)
        _print_result(code, name, result)
    except Exception as exc:
        print(f"symbol={code} name={name or ''} status=error source=unknown updated_at=未知 rows=0 message={exc}")


def _refresh_index(provider: MarketDataProvider, code: str, name: str | None) -> None:
    try:
        result = provider.get_index_daily(code, name or code, force_refresh=True)
        _print_result(code, name, result)
    except Exception as exc:
        print(f"symbol={code} name={name or ''} status=error source=unknown updated_at=未知 rows=0 message={exc}")


def main() -> None:
    parser = argparse.ArgumentParser(description="刷新股票或指数日 K 数据。")
    parser.add_argument("symbol", nargs="?", help="股票代码或内置股票名称")
    parser.add_argument("--watchlist", action="store_true", help="刷新 config/watchlist.json 中的自选股")
    parser.add_argument("--indices", action="store_true", help="刷新 config/watchlist.json 中的指数")
    parser.add_argument("--all", action="store_true", help="刷新自选股和指数")
    args = parser.parse_args()

    init_db()
    provider = MarketDataProvider()

    if args.watchlist or args.all:
        for item in get_watchlist_stocks():
            _refresh_stock(provider, item["code"], item.get("name"))

    if args.indices or args.all:
        for item in get_watchlist_indices():
            _refresh_index(provider, item["code"], item.get("name"))

    if args.symbol:
        code, name = resolve_stock(args.symbol, args.symbol)
        if not code:
            raise SystemExit("无法识别股票，请输入 6 位股票代码或内置股票名称。")
        _refresh_stock(provider, code, name)

    if not any([args.symbol, args.watchlist, args.indices, args.all]):
        parser.error("请提供股票代码，或使用 --watchlist / --indices / --all")


if __name__ == "__main__":
    main()
