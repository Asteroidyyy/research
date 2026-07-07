from datetime import datetime, timedelta

from config import ANNOUNCEMENT_CACHE_DAYS, NEWS_CACHE_DAYS, NEWS_CACHE_TTL_HOURS, USE_MOCK_NEWS
from analysis.news_classifier import classify_news_items
from data_providers.announcement_provider import AnnouncementProvider
from data_providers.news_filter import filter_relevant_news, sort_news_items
from data_providers.real_news_provider import RealNewsProvider
from schemas.news import NewsItem, NewsResult
from storage.news_repository import NewsRepository, deduplicate_news_items


class NewsProvider:
    def __init__(
        self,
        announcement_provider: AnnouncementProvider | None = None,
        real_news_provider: RealNewsProvider | None = None,
        repository: NewsRepository | None = None,
        use_mock_news: bool | None = None,
    ):
        self.announcement_provider = announcement_provider or AnnouncementProvider()
        self.real_news_provider = real_news_provider or RealNewsProvider()
        self.repository = repository or NewsRepository()
        self.use_mock_news = USE_MOCK_NEWS if use_mock_news is None else use_mock_news

    def fetch(self, stock_code: str, stock_name: str | None = None, force_refresh: bool = False, save_cache: bool = True) -> NewsResult:
        cached = self.repository.get_recent_news(stock_code)
        if not force_refresh and _cache_is_fresh(cached):
            return cached

        announcement_result = self.announcement_provider.fetch_stock_announcements(stock_code, stock_name)
        news_result = self.real_news_provider.fetch_stock_news(stock_code, stock_name)
        real_results = [result for result in (announcement_result, news_result) if result.data_status == "real"]
        raw_items = [item for result in real_results for item in result.items]
        filtered_items = filter_relevant_news(raw_items, stock_code, stock_name)
        recent_filtered_items = _filter_recent_items(filtered_items)
        stale_count = len(filtered_items) - len(recent_filtered_items)
        items = sort_news_items(classify_news_items(deduplicate_news_items(recent_filtered_items)))
        for item in items:
            item.stock_code = item.stock_code or stock_code
            item.stock_name = item.stock_name or stock_name

        if real_results and items:
            if items and save_cache:
                self.repository.save_news_items(items)
            source = ", ".join(result.source for result in real_results)
            messages = [result.message for result in real_results if result.message]
            return NewsResult(
                items=items,
                source=source,
                updated_at=datetime.now(),
                data_status="real",
                using_cache=False,
                message="; ".join(messages),
                raw_columns=_merge_raw_columns(real_results),
                provider_errors=[error for result in real_results for error in result.provider_errors],
                diagnostics={"raw_count": len(raw_items), "filtered_count": len(items), "stale_filtered_count": stale_count},
            )

        if real_results:
            source = ", ".join(result.source for result in real_results)
            messages = [result.message for result in real_results if result.message]
            if stale_count and filtered_items:
                messages.append("存在新闻/公告但发布时间较早，未纳入近期事件判断")
            elif raw_items:
                messages.append("真实源返回条目但未通过相关性过滤")
            else:
                messages.append("真实源返回为空")
            diagnostics = {
                "raw_count": len(raw_items),
                "filtered_count": 0,
                "stale_filtered_count": stale_count,
                "real_empty": True,
            }
            provider_errors = [error for result in real_results for error in result.provider_errors]
            if cached.items:
                cached.message = f"真实源返回为空，已使用缓存新闻；{'; '.join(messages)}"
                cached.provider_errors = provider_errors
                cached.diagnostics = {**diagnostics, "fallback": "real_empty_cache_fallback"}
                return cached
            return NewsResult(
                items=[],
                source=source,
                updated_at=datetime.now(),
                data_status="real",
                using_cache=False,
                message="; ".join(messages),
                raw_columns=_merge_raw_columns(real_results),
                provider_errors=provider_errors,
                diagnostics=diagnostics,
            )

        if cached.items:
            cached.message = f"real news unavailable, using cached news; {announcement_result.message}; {news_result.message}"
            return cached

        if self.use_mock_news:
            name = stock_name or stock_code
            return NewsResult(
                items=[
                    NewsItem(
                        title=f"{name} 新闻接口占位：USE_MOCK_NEWS=true",
                        source="mock_news_provider",
                        stock_code=stock_code,
                        stock_name=stock_name,
                        is_announcement=False,
                    )
                ],
                source="mock_news_provider",
                updated_at=datetime.now(),
                data_status="mock",
                using_cache=False,
                message="mock news enabled by USE_MOCK_NEWS=true",
            )

        return NewsResult(
            items=[],
            source="news_provider",
            updated_at=datetime.now(),
            data_status="unavailable",
            using_cache=False,
            message=f"{announcement_result.message}; {news_result.message}",
        )


def _cache_is_fresh(result: NewsResult) -> bool:
    if not result.items or not result.updated_at:
        return False
    return result.updated_at >= datetime.now() - timedelta(hours=NEWS_CACHE_TTL_HOURS)


def _merge_raw_columns(results: list[NewsResult]) -> list[str] | None:
    columns: list[str] = []
    for result in results:
        for column in result.raw_columns or []:
            if column not in columns:
                    columns.append(column)
    return columns or None


def _filter_recent_items(items: list[NewsItem]) -> list[NewsItem]:
    since = datetime.now() - timedelta(days=max(NEWS_CACHE_DAYS, ANNOUNCEMENT_CACHE_DAYS))
    return [item for item in items if _item_effective_time(item) and _item_effective_time(item) >= since]


def _item_effective_time(item: NewsItem) -> datetime | None:
    return item.publish_time or item.updated_at
