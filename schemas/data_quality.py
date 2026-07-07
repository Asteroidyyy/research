from typing import Optional

from pydantic import BaseModel, Field


class DataQualitySummary(BaseModel):
    stock_market_status: str = "unavailable"
    stock_market_source: str = ""
    index_market_status: str = "unavailable"
    index_market_source: str = ""
    news_source_status: str = "unavailable"
    news_source: str = ""
    announcement_source_status: str = "unavailable"
    kline_start_date: Optional[str] = None
    kline_end_date: Optional[str] = None
    latest_news_publish_time: Optional[str] = None
    latest_announcement_publish_time: Optional[str] = None
    warnings: list[str] = Field(default_factory=list)
