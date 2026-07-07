from datetime import datetime
from pathlib import Path
import pandas as pd
from config import MARKET_CACHE_TTL_HOURS
from data_providers.akshare_provider import AkshareProvider
from data_providers.freshness import daily_bar_note, get_market_session, is_daily_bar_fresh
from schemas.market import DataStatus, MarketDataResult
from storage.db import get_connection


class MarketDataProvider:
    def __init__(self, akshare_provider: AkshareProvider | None = None, db_path: Path | None = None):
        self.akshare = akshare_provider or AkshareProvider()
        self.db_path = db_path

    def get_stock_daily(self, symbol: str, name: str | None = None, force_refresh: bool = False) -> MarketDataResult:
        return self._get_daily(symbol, name, is_index=False, force_refresh=force_refresh)

    def get_index_daily(self, symbol: str = "000001", name: str = "上证指数", force_refresh: bool = False) -> MarketDataResult:
        return self._get_daily(symbol, name, is_index=True, force_refresh=force_refresh)

    def _get_daily(self, symbol: str, name: str | None, is_index: bool, force_refresh: bool) -> MarketDataResult:
        cached = self._read_cache(symbol)
        if not force_refresh and self._is_cache_fresh(cached):
            return MarketDataResult(symbol=symbol, name=name, data=cached, status=self._status("sqlite_cache", cached, True, "cache"))

        try:
            df = self.akshare.fetch_index_daily(symbol) if is_index else self.akshare.fetch_stock_daily(symbol)
            if df.empty:
                raise ValueError("AkShare 返回空数据")
            self._write_cache(symbol, name, df, self.akshare.source)
            fresh = self._read_cache(symbol)
            return MarketDataResult(symbol=symbol, name=name, data=fresh, status=self._status(self.akshare.source, fresh, False, "fresh"))
        except Exception as exc:
            if cached is not None and not cached.empty:
                status = self._status("sqlite_cache", cached, True, "cache")
                status.message = f"AkShare 获取失败，使用缓存数据: {exc}"
                return MarketDataResult(symbol=symbol, name=name, data=cached, status=status)
            return MarketDataResult(
                symbol=symbol,
                name=name,
                data=pd.DataFrame(),
                status=DataStatus(source=self.akshare.source, using_cache=False, data_status="insufficient", message=f"数据不足: {exc}"),
            )

    def _read_cache(self, symbol: str) -> pd.DataFrame:
        with self._connection() as conn:
            rows = conn.execute(
                """
                SELECT trade_date, open, high, low, close, volume, amount, updated_at
                FROM market_bars
                WHERE symbol = ?
                ORDER BY trade_date
                """,
                (symbol,),
            ).fetchall()
        return pd.DataFrame([dict(row) for row in rows])

    def _write_cache(self, symbol: str, name: str | None, df: pd.DataFrame, source: str) -> None:
        updated_at = datetime.now().isoformat(timespec="seconds")
        with self._connection() as conn:
            for _, row in df.iterrows():
                conn.execute(
                    """
                    INSERT OR REPLACE INTO market_bars
                    (symbol, name, trade_date, open, high, low, close, volume, amount, source, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        symbol,
                        name,
                        str(row["trade_date"]),
                        float(row["open"]),
                        float(row["high"]),
                        float(row["low"]),
                        float(row["close"]),
                        float(row.get("volume", 0) or 0),
                        None if pd.isna(row.get("amount")) else float(row.get("amount", 0) or 0),
                        source,
                        updated_at,
                    ),
                )

    def _is_cache_fresh(self, df: pd.DataFrame) -> bool:
        if df is None or df.empty or "updated_at" not in df:
            return False
        latest_update = pd.to_datetime(df["updated_at"]).max().to_pydatetime()
        if (datetime.now() - latest_update).total_seconds() > MARKET_CACHE_TTL_HOURS * 3600:
            return False
        latest_trade_date = str(df["trade_date"].max()) if "trade_date" in df else None
        return is_daily_bar_fresh("cache", latest_trade_date, latest_update)

    def _status(self, source: str, df: pd.DataFrame, using_cache: bool, data_status: str) -> DataStatus:
        updated_at = None
        earliest_trade_date = None
        latest_trade_date = None
        if df is not None and not df.empty and "updated_at" in df:
            updated_at = pd.to_datetime(df["updated_at"]).max().to_pydatetime()
        if df is not None and not df.empty and "trade_date" in df:
            earliest_trade_date = str(df["trade_date"].min())
            latest_trade_date = str(df["trade_date"].max())
        return DataStatus(
            source=source,
            updated_at=updated_at,
            using_cache=using_cache,
            data_status=data_status,
            earliest_trade_date=earliest_trade_date,
            latest_trade_date=latest_trade_date,
            market_session=get_market_session(),
            daily_bar_note=daily_bar_note(data_status, latest_trade_date, updated_at),
        )

    def _connection(self):
        return get_connection(self.db_path) if self.db_path else get_connection()
