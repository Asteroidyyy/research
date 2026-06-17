import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from data_providers.announcement_provider import AnnouncementProvider
from data_providers.news_provider import NewsProvider
from data_providers.real_news_provider import RealNewsProvider
from data_providers.watchlist import get_watchlist_stocks


def main() -> None:
    parser = argparse.ArgumentParser(description="诊断真实新闻/公告 provider 的运行态字段和样本。")
    parser.add_argument("--stock", help="股票代码")
    parser.add_argument("--name", help="股票名称")
    parser.add_argument("--watchlist", action="store_true", help="诊断自选股")
    parser.add_argument("--limit", type=int, default=5, help="样本条数")
    parser.add_argument("--save-cache", action="store_true", help="通过统一 NewsProvider 正常流程写入缓存")
    args = parser.parse_args()

    targets = get_watchlist_stocks() if args.watchlist else [{"code": args.stock, "name": args.name}]
    if not targets or not targets[0].get("code"):
        parser.error("请使用 --stock 指定股票，或使用 --watchlist")

    for target in targets:
        code = target["code"]
        name = target.get("name")
        print(f"\n## {code} {name or ''}".strip())
        _diagnose_provider("AnnouncementProvider", lambda: AnnouncementProvider().fetch_stock_announcements(code, name, args.limit))
        _diagnose_provider("RealNewsProvider", lambda: RealNewsProvider().fetch_stock_news(code, name, args.limit))
        if args.save_cache:
            _diagnose_provider("Unified NewsProvider", lambda: NewsProvider().fetch(code, name, force_refresh=True, save_cache=True))
        else:
            _diagnose_provider(
                "Unified NewsProvider",
                lambda: NewsProvider().fetch(code, name, force_refresh=True, save_cache=False),
            )


def _diagnose_provider(name: str, fetcher) -> None:
    try:
        result = fetcher()
        status = result.data_status if result.data_status in {"cache", "mock", "unavailable"} else "success"
        payload = {
            "provider": name,
            "status": status,
            "source": result.source,
            "updated_at": result.updated_at.isoformat(timespec="seconds") if result.updated_at else None,
            "using_cache": result.using_cache,
            "item_count": len(result.items),
            "raw_columns": result.raw_columns,
            "provider_errors": result.provider_errors,
            "message": result.message,
            "first_item": result.items[0].model_dump(mode="json") if result.items else None,
            "diagnostics": result.diagnostics,
        }
    except Exception as exc:
        payload = {"provider": name, "status": "error", "error_message": str(exc)[:500]}
    print(json.dumps(payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
