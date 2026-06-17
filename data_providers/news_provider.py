from datetime import datetime, timedelta

from config import NEWS_CACHE_TTL_HOURS, USE_MOCK_NEWS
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
        items = sort_news_items(classify_news_items(deduplicate_news_items(filtered_items)))
        for item in items:
            item.stock_code = item.stock_code or stock_code
            item.stock_name = item.stock_name or stock_name

        if real_results:
            if items and save_cache:
                self.repository.save_news_items(items)
            source = ", ".join(result.source for result in real_results)
            messages = [result.message for result in real_results if result.message]
            if raw_items and not items:
                messages.append("raw items found but none passed relevance filter")
            return NewsResult(
                items=items,
                source=source,
                updated_at=datetime.now(),
                data_status="real",
                using_cache=False,
                message="; ".join(messages),
                raw_columns=_merge_raw_columns(real_results),
                provider_errors=[error for result in real_results for error in result.provider_errors],
                diagnostics={"raw_count": len(raw_items), "filtered_count": len(items)},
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
