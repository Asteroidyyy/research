from typing import Literal, Optional
from pydantic import BaseModel


class UserIntent(BaseModel):
    query: str
    stock_code: Optional[str] = None
    stock_name: Optional[str] = None
    selected_index_code: Optional[str] = None
    selected_index_name: Optional[str] = None
    selected_index_note: str = ""
    period: Literal["短线", "中线"] = "短线"
    risk_preference: Literal["保守", "平衡", "激进"] = "平衡"
    status: Literal["ok", "unrecognized_stock"] = "ok"
    message: str = ""
