from datetime import datetime
from typing import Literal, Optional
from pydantic import BaseModel
import pandas as pd


class DataStatus(BaseModel):
    source: str
    updated_at: Optional[datetime] = None
    using_cache: bool = False
    data_status: Literal["fresh", "cache", "insufficient"] = "insufficient"
    earliest_trade_date: Optional[str] = None
    latest_trade_date: Optional[str] = None
    market_session: Optional[str] = None
    daily_bar_note: str = ""
    message: str = ""


class MarketDataResult(BaseModel):
    symbol: str
    name: Optional[str] = None
    data: pd.DataFrame
    status: DataStatus

    model_config = {"arbitrary_types_allowed": True}
