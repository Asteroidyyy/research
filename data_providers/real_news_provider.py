from datetime import datetime

import pandas as pd

from data_providers.announcement_provider import _normalize_news_rows
from schemas.news import NewsResult


class RealNewsProvider:
    source = "akshare_stock_news"

    def _ak(self):
        import akshare as ak

        return ak

    def fetch_stock_news(self, stock_code: str, stock_name: str | None = None, limit: int = 20) -> NewsResult:
        try:
            raw, source = self._fetch_raw(stock_code)
            items = _normalize_news_rows(raw, stock_code, stock_name, source, False, limit)
            return NewsResult(
                items=items,
                source=source,
                updated_at=datetime.now(),
                data_status="real",
                using_cache=False,
                message="no news found" if not items else "",
            )
        except Exception as exc:
            return NewsResult(
                items=[],
                source=self.source,
                updated_at=datetime.now(),
                data_status="unavailable",
                using_cache=False,
                message=f"news fetch failed: {str(exc)[:200]}",
            )

    def _fetch_raw(self, stock_code: str) -> tuple[pd.DataFrame, str]:
        ak = self._ak()
        attempts = [
            ("akshare:stock_news_em", "stock_news_em", {"symbol": stock_code}),
            ("akshare:stock_individual_info_em", "stock_individual_info_em", {"symbol": stock_code}),
        ]
        last_error: Exception | None = None
        for source, func_name, kwargs in attempts:
            func = getattr(ak, func_name, None)
            if func is None:
                continue
            try:
                raw = func(**kwargs)
                if raw is None:
                    return pd.DataFrame(), source
                return raw, source
            except TypeError:
                try:
                    raw = func(stock_code)
                    return raw if raw is not None else pd.DataFrame(), source
                except Exception as exc:
                    last_error = exc
            except Exception as exc:
                last_error = exc
        raise RuntimeError(last_error or "no supported AkShare news interface found")
