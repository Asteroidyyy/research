from datetime import datetime

from data_providers.freshness import daily_bar_note, get_market_session, is_daily_bar_fresh


def test_weekend_session():
    assert get_market_session(datetime(2024, 1, 6, 10, 0)) == "weekend"


def test_trading_session():
    assert get_market_session(datetime(2024, 1, 2, 10, 0)) == "trading"
    assert get_market_session(datetime(2024, 1, 2, 13, 30)) == "trading"


def test_post_market_session():
    assert get_market_session(datetime(2024, 1, 2, 15, 30)) == "post_market"


def test_daily_bar_freshness_weekend_accepts_recent_cache():
    assert is_daily_bar_fresh("cache", "2024-01-05", datetime(2024, 1, 5, 16, 0), datetime(2024, 1, 6, 10, 0))


def test_daily_bar_freshness_after_close_requires_today_update():
    assert is_daily_bar_fresh("cache", "2024-01-02", datetime(2024, 1, 2, 15, 20), datetime(2024, 1, 2, 15, 35))
    assert not is_daily_bar_fresh("cache", "2024-01-01", datetime(2024, 1, 1, 16, 0), datetime(2024, 1, 2, 15, 35))


def test_daily_bar_note_trading_warns_incomplete():
    note = daily_bar_note("cache", "2024-01-02", datetime(2024, 1, 2, 10, 0), datetime(2024, 1, 2, 10, 30))
    assert "未完成" in note
