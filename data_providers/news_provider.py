from datetime import datetime, timedelta

from config import NEWS_CACHE_TTL_HOURS, USE_MOCK_NEWS
from data_providers.announcement_provider import AnnouncementProvider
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

    def fetch(self, stock_code: str, stock_name: str | None = None, force_refresh: bool = False) -> NewsResult:
        cached = self.repository.get_recent_news(stock_code)
        if not force_refresh and _cache_is_fresh(cached):
            return cached

        announcement_result = self.announcement_provider.fetch_stock_announcements(stock_code, stock_name)
        news_result = self.real_news_provider.fetch_stock_news(stock_code, stock_name)
        real_results = [result for result in (announcement_result, news_result) if result.data_status == "real"]
        items = deduplicate_news_items([item for result in real_results for item in result.items])

        if real_results:
            if items:
                self.repository.save_news_items(items)
            source = ", ".join(result.source for result in real_results)
            return NewsResult(
                items=items,
                source=source,
                updated_at=datetime.now(),
                data_status="real",
                using_cache=False,
                message="; ".join(result.message for result in real_results if result.message),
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
