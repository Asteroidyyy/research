from datetime import datetime

import pandas as pd

from data_providers.announcement_provider import _call_akshare, _has_valid_news_rows, _normalize_news_rows, _raw_columns, _to_dataframe
from schemas.news import NewsResult


class RealNewsProvider:
    source = "akshare_stock_news"

    def _ak(self):
        import akshare as ak

        return ak

    def fetch_stock_news(self, stock_code: str, stock_name: str | None = None, limit: int = 20) -> NewsResult:
        try:
            raw, source, errors = self._fetch_raw(stock_code, stock_name, limit)
            items = _normalize_news_rows(raw, stock_code, stock_name, source, False, limit)
            return NewsResult(
                items=items,
                source=source,
                updated_at=datetime.now(),
                data_status="real",
                using_cache=False,
                message="no valid news found" if not items else "",
                raw_columns=_raw_columns(raw),
                provider_errors=errors,
                diagnostics={"raw_count": len(raw) if raw is not None else 0},
            )
        except Exception as exc:
            return NewsResult(
                items=[],
                source=self.source,
                updated_at=datetime.now(),
                data_status="unavailable",
                using_cache=False,
                message=f"news fetch failed: {str(exc)[:200]}",
                provider_errors=[str(exc)[:500]],
            )

    def _fetch_raw(self, stock_code: str, stock_name: str | None = None, limit: int = 20) -> tuple[pd.DataFrame, str, list[str]]:
        ak = self._ak()
        attempts = [
            ("akshare:stock_news_em", "stock_news_em", {"symbol": stock_code}),
            ("akshare:stock_individual_info_em", "stock_individual_info_em", {"symbol": stock_code}),
        ]
        errors: list[str] = []
        saw_response = False
        for source, func_name, kwargs in attempts:
            func = getattr(ak, func_name, None)
            if func is None:
                errors.append(f"{func_name}: interface not found")
                continue
            try:
                df = _call_akshare(func, kwargs, stock_code)
                saw_response = True
                if _has_valid_news_rows(df, stock_code, stock_name, source, False, limit):
                    return df, source, errors
                errors.append(f"{func_name}: empty or unparsable news data")
            except TypeError:
                try:
                    raw = func(stock_code)
                    df = _to_dataframe(raw) if raw is not None else pd.DataFrame()
                    saw_response = True
                    if _has_valid_news_rows(df, stock_code, stock_name, source, False, limit):
                        return df, source, errors
                    errors.append(f"{func_name}: empty or unparsable news data")
                except Exception as exc:
                    errors.append(f"{func_name}: {str(exc)[:200]}")
            except Exception as exc:
                errors.append(f"{func_name}: {str(exc)[:200]}")
        if saw_response:
            return pd.DataFrame(), self.source, errors
        raise RuntimeError("; ".join(errors) or "no supported AkShare news interface found")
