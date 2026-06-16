import json

from data_providers.watchlist import get_watchlist_indices, get_watchlist_stocks, load_watchlist


def test_load_default_watchlist():
    data = load_watchlist()
    assert data["stocks"]
    assert data["indices"]


def test_missing_file_returns_default(tmp_path):
    data = load_watchlist(tmp_path / "missing.json")
    assert any(item["code"] == "300442" for item in data["stocks"])


def test_parse_stock_and_index_lists(tmp_path):
    path = tmp_path / "watchlist.json"
    path.write_text(
        json.dumps(
            {
                "stocks": [{"code": "123456", "name": "测试股票"}],
                "indices": [{"code": "000001", "name": "上证指数"}],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    assert get_watchlist_stocks(path) == [{"code": "123456", "name": "测试股票"}]
    assert get_watchlist_indices(path) == [{"code": "000001", "name": "上证指数"}]
