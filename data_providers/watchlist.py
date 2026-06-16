import json
from pathlib import Path
from typing import Any

from config import BASE_DIR


DEFAULT_WATCHLIST: dict[str, list[dict[str, str]]] = {
    "stocks": [
        {"code": "300442", "name": "润泽科技"},
        {"code": "002475", "name": "立讯精密"},
        {"code": "688008", "name": "澜起科技"},
        {"code": "600875", "name": "东方电气"},
        {"code": "601899", "name": "紫金矿业"},
        {"code": "000792", "name": "盐湖股份"},
    ],
    "indices": [
        {"code": "000001", "name": "上证指数"},
        {"code": "399006", "name": "创业板指"},
        {"code": "000300", "name": "沪深300"},
        {"code": "000688", "name": "科创50"},
    ],
}


def load_watchlist(path: str | Path | None = None) -> dict[str, list[dict[str, str]]]:
    watchlist_path = Path(path) if path else BASE_DIR / "config" / "watchlist.json"
    if not watchlist_path.exists():
        return DEFAULT_WATCHLIST

    with watchlist_path.open("r", encoding="utf-8") as fh:
        raw: dict[str, Any] = json.load(fh)

    return {
        "stocks": _normalize_items(raw.get("stocks", [])),
        "indices": _normalize_items(raw.get("indices", [])),
    }


def get_watchlist_stocks(path: str | Path | None = None) -> list[dict[str, str]]:
    return load_watchlist(path)["stocks"]


def get_watchlist_indices(path: str | Path | None = None) -> list[dict[str, str]]:
    return load_watchlist(path)["indices"]


def _normalize_items(items: Any) -> list[dict[str, str]]:
    normalized: list[dict[str, str]] = []
    if not isinstance(items, list):
        return normalized
    for item in items:
        if not isinstance(item, dict):
            continue
        code = str(item.get("code", "")).strip()
        name = str(item.get("name", "")).strip()
        if code:
            normalized.append({"code": code, "name": name})
    return normalized
