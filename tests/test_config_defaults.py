import config
from data_providers.index_selector import DEFAULT_INDEX
from data_providers.watchlist import load_watchlist


def test_config_defaults_available():
    assert config.DEFAULT_INDEX_CODE
    assert config.DEFAULT_INDEX_NAME
    assert config.MARKET_CACHE_TTL_HOURS > 0
    assert config.NEWS_CACHE_DAYS > 0
    assert config.ANNOUNCEMENT_CACHE_DAYS > 0


def test_default_index_uses_config():
    assert DEFAULT_INDEX["code"] == config.DEFAULT_INDEX_CODE
    assert DEFAULT_INDEX["name"] == config.DEFAULT_INDEX_NAME


def test_watchlist_path_config_loads():
    data = load_watchlist()
    assert "stocks" in data
    assert "indices" in data
