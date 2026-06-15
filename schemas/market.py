from datetime import datetime
from typing import Literal, Optional
from pydantic import BaseModel
import pandas as pd


class DataStatus(BaseModel):
    source: str
    updated_at: Optional[datetime] = None
    using_cache: bool = False
    data_status: Literal["fresh", "cache", "insufficient"] = "insufficient"
    message: str = ""


class MarketDataResult(BaseModel):
    symbol: str
    name: Optional[str] = None
    data: pd.DataFrame
    status: DataStatus

    model_config = {"arbitrary_types_allowed": True}

