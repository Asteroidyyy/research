import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from data_providers.market_data_provider import MarketDataProvider
from data_providers.stock_mapping import resolve_stock
from storage.db import init_db


def main() -> None:
    parser = argparse.ArgumentParser(description="按需刷新单只股票日 K 数据。")
    parser.add_argument("symbol", help="股票代码或内置股票名称")
    args = parser.parse_args()

    init_db()
    code, name = resolve_stock(args.symbol, args.symbol)
    if not code:
        raise SystemExit("无法识别股票，请输入 6 位股票代码或内置股票名称。")
    result = MarketDataProvider().get_stock_daily(code, name, force_refresh=True)
    print(f"{code} {name or ''}: {result.status.data_status}, source={result.status.source}, message={result.status.message}")


if __name__ == "__main__":
    main()

