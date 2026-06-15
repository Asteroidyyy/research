from datetime import datetime
from pydantic import BaseModel, Field


class NewsItem(BaseModel):
    title: str
    source: str
    published_at: datetime
    is_mock: bool = True


class NewsResult(BaseModel):
    items: list[NewsItem] = Field(default_factory=list)
    source: str = "mock_news_provider"
    updated_at: datetime = Field(default_factory=datetime.now)
    data_status: str = "mock"
    message: str = "新闻模块当前为占位数据，未接入真实新闻 API。"


class NewsProvider:
    def fetch(self, stock_code: str, stock_name: str | None = None) -> NewsResult:
        name = stock_name or stock_code
        return NewsResult(
            items=[
                NewsItem(
                    title=f"{name} 新闻接口占位：第一版未接入真实新闻源",
                    source="mock",
                    published_at=datetime.now(),
                )
            ]
        )

