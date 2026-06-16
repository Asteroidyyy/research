from datetime import date, datetime, time
from typing import Literal


MarketSession = Literal["pre_market", "trading", "lunch_break", "post_market", "weekend"]


def get_market_session(now: datetime | None = None) -> MarketSession:
    current = now or datetime.now()
    if current.weekday() >= 5:
        return "weekend"

    current_time = current.time()
    if time(9, 30) <= current_time <= time(11, 30):
        return "trading"
    if time(11, 30) < current_time < time(13, 0):
        return "lunch_break"
    if time(13, 0) <= current_time <= time(15, 0):
        return "trading"
    if current_time >= time(15, 10):
        return "post_market"
    return "pre_market"


def is_daily_bar_fresh(
    data_status: str,
    latest_trade_date: str | date | None,
    updated_at: datetime | None,
    now: datetime | None = None,
) -> bool:
    if data_status == "insufficient" or latest_trade_date is None or updated_at is None:
        return False

    current = now or datetime.now()
    session = get_market_session(current)
    latest_date = _to_date(latest_trade_date)
    if latest_date is None:
        return False

    if session == "weekend":
        return True

    today = current.date()
    if session == "pre_market":
        return latest_date < today or updated_at.date() == today
    if session in {"trading", "lunch_break"}:
        return updated_at.date() == today
    if session == "post_market":
        if current.time() >= time(15, 30):
            return latest_date == today and updated_at.time() >= time(15, 10)
        return updated_at.date() == today
    return False


def is_daily_bar_complete(latest_trade_date: str | date | None, now: datetime | None = None) -> bool:
    current = now or datetime.now()
    session = get_market_session(current)
    latest_date = _to_date(latest_trade_date)
    if latest_date is None:
        return False
    if session == "weekend":
        return True
    if latest_date < current.date():
        return True
    return session == "post_market" and current.time() >= time(15, 10)


def daily_bar_note(
    data_status: str,
    latest_trade_date: str | date | None,
    updated_at: datetime | None,
    now: datetime | None = None,
) -> str:
    current = now or datetime.now()
    session = get_market_session(current)
    latest_date = _to_date(latest_trade_date)

    if data_status == "insufficient" or latest_date is None:
        return "日 K 数据不足，无法确认行情完整性。"
    if session == "weekend":
        return "当前为周末，使用最近缓存日 K 数据即可。"
    if session in {"trading", "lunch_break"}:
        return "当前可能处于交易时段或午间休市，最新日 K 可能是盘中未完成数据。"
    if session == "post_market" and current.time() >= time(15, 30):
        if is_daily_bar_fresh(data_status, latest_date, updated_at, current):
            return "当前为盘后，缓存可视为当日完整日 K 数据。"
        return "当前为 15:30 后，建议刷新当日完整日 K 数据。"
    if session == "pre_market":
        return "当前为盘前，最近一个交易日缓存可作为参考。"
    return "日 K 数据状态正常。"


def _to_date(value: str | date | None) -> date | None:
    if value is None:
        return None
    if isinstance(value, date):
        return value
    try:
        return datetime.strptime(str(value)[:10], "%Y-%m-%d").date()
    except ValueError:
        return None
