from datetime import datetime
from typing import Any

import pandas as pd

from schemas.news import NewsItem, NewsResult


class AnnouncementProvider:
    source = "akshare_announcements"

    def _ak(self):
        import akshare as ak

        return ak

    def fetch_stock_announcements(self, stock_code: str, stock_name: str | None = None, limit: int = 20) -> NewsResult:
        try:
            raw, source, errors = self._fetch_raw(stock_code, stock_name, limit)
            items = _normalize_news_rows(raw, stock_code, stock_name, source, True, limit)
            return NewsResult(
                items=items,
                source=source,
                updated_at=datetime.now(),
                data_status="real",
                using_cache=False,
                message="no valid announcements found" if not items else "",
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
                message=f"announcement fetch failed: {str(exc)[:200]}",
                provider_errors=[str(exc)[:500]],
            )

    def _fetch_raw(self, stock_code: str, stock_name: str | None = None, limit: int = 20) -> tuple[pd.DataFrame, str, list[str]]:
        ak = self._ak()
        attempts = [
            ("akshare:stock_notice_report", "stock_notice_report", {"symbol": stock_code}),
            ("akshare:stock_zh_a_disclosure_report_cninfo", "stock_zh_a_disclosure_report_cninfo", {"symbol": stock_code}),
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
                if _has_valid_news_rows(df, stock_code, stock_name, source, True, limit):
                    return df, source, errors
                errors.append(f"{func_name}: empty or unparsable announcement data")
            except TypeError:
                try:
                    raw = func(stock_code)
                    df = _to_dataframe(raw) if raw is not None else pd.DataFrame()
                    saw_response = True
                    if _has_valid_news_rows(df, stock_code, stock_name, source, True, limit):
                        return df, source, errors
                    errors.append(f"{func_name}: empty or unparsable announcement data")
                except Exception as exc:
                    errors.append(f"{func_name}: {str(exc)[:200]}")
            except Exception as exc:
                errors.append(f"{func_name}: {str(exc)[:200]}")
        if saw_response:
            return pd.DataFrame(), self.source, errors
        raise RuntimeError("; ".join(errors) or "no supported AkShare announcement interface found")


def _normalize_news_rows(
    raw: pd.DataFrame,
    stock_code: str,
    stock_name: str | None,
    source: str,
    is_announcement: bool,
    limit: int,
) -> list[NewsItem]:
    if raw is None or raw.empty:
        return []
    rows = raw.head(limit).to_dict("records")
    items: list[NewsItem] = []
    for row in rows:
        title = _pick(row, ["公告标题", "新闻标题", "title", "标题", "公告名称", "notice_title", "name"])
        if not title:
            continue
        items.append(
            NewsItem(
                title=str(title),
                url=_as_optional_str(_pick(row, ["url", "公告链接", "新闻链接", "链接", "网址", "attach_url", "adjunctUrl"])),
                source=source,
                publish_time=_parse_time(_pick(row, ["公告日期", "publish_time", "发布时间", "日期", "公告时间", "notice_date"])),
                summary=_as_optional_str(_pick(row, ["summary", "摘要", "内容"])),
                stock_code=stock_code if is_announcement else _as_optional_str(_pick(row, ["stock_code", "股票代码", "代码"])),
                stock_name=stock_name if is_announcement else _as_optional_str(_pick(row, ["stock_name", "股票名称", "名称"])),
                is_announcement=is_announcement,
                updated_at=datetime.now(),
            )
        )
    return items


def _pick(row: dict[str, Any], candidates: list[str]) -> Any:
    for key in candidates:
        if key in row and pd.notna(row[key]) and row[key] != "":
            return row[key]
    return None


def _as_optional_str(value: Any) -> str | None:
    return str(value) if value is not None else None


def _parse_time(value: Any) -> datetime | None:
    if value is None or pd.isna(value):
        return None
    try:
        return pd.to_datetime(value).to_pydatetime()
    except Exception:
        return None


def _call_akshare(func, kwargs: dict[str, Any], stock_code: str) -> pd.DataFrame:
    raw = func(**kwargs)
    return _to_dataframe(raw) if raw is not None else pd.DataFrame()


def _has_valid_news_rows(
    raw: pd.DataFrame,
    stock_code: str,
    stock_name: str | None,
    source: str,
    is_announcement: bool,
    limit: int,
) -> bool:
    items = _normalize_news_rows(raw, stock_code, stock_name, source, is_announcement, limit)
    return bool(items) and any(item.publish_time for item in items)


def _to_dataframe(raw: Any) -> pd.DataFrame:
    if isinstance(raw, pd.DataFrame):
        return raw
    if isinstance(raw, list):
        return pd.DataFrame(raw)
    if isinstance(raw, dict):
        return pd.DataFrame([raw])
    return pd.DataFrame()


def _raw_columns(raw: pd.DataFrame | None) -> list[str] | None:
    if raw is None:
        return None
    return [str(col) for col in raw.columns]
