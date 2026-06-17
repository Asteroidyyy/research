from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field


NewsDataStatus = Literal["real", "mock", "cache", "unavailable"]
NewsSentiment = Literal["positive", "neutral", "negative", "unknown"]


class NewsItem(BaseModel):
    title: str
    url: Optional[str] = None
    source: str
    publish_time: Optional[datetime] = None
    summary: Optional[str] = None
    stock_code: Optional[str] = None
    stock_name: Optional[str] = None
    event_type: Optional[str] = None
    sentiment: NewsSentiment = "unknown"
    impact_score: int = 0
    is_announcement: bool = False
    updated_at: datetime = Field(default_factory=datetime.now)


class NewsResult(BaseModel):
    items: list[NewsItem] = Field(default_factory=list)
    source: str
    updated_at: Optional[datetime] = Field(default_factory=datetime.now)
    data_status: NewsDataStatus = "unavailable"
    using_cache: bool = False
    message: str = ""
    raw_columns: Optional[list[str]] = None
    provider_errors: list[str] = Field(default_factory=list)
    diagnostics: Optional[dict] = None
