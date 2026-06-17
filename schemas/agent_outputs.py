from typing import Literal, Optional
from pydantic import BaseModel, Field


class TechnicalOutput(BaseModel):
    period: str = "短线"
    trend: str = "数据不足"
    latest_close: Optional[float] = None
    latest_trade_date: Optional[str] = None
    ma_summary: str = ""
    atr14: Optional[float] = None
    close_to_ma20_pct: Optional[float] = None
    recent_5d_return: Optional[float] = None
    recent_20d_return: Optional[float] = None
    volatility_20d: Optional[float] = None
    support_levels: list[float] = Field(default_factory=list)
    resistance_levels: list[float] = Field(default_factory=list)
    key_level: Optional[float] = None
    volume_price_relation: str = ""
    technical_rating: Literal["bullish", "neutral_bullish", "neutral", "neutral_bearish", "bearish"] = "neutral"
    buy_zone: list[float] = Field(default_factory=list)
    stop_loss: Optional[float] = None
    reasoning: list[str] = Field(default_factory=list)
    period_note: str = ""
    confidence: float = 0.0


class IndexOutput(BaseModel):
    market_state: str = "数据不足"
    index_trend: str = "数据不足"
    support_levels: list[float] = Field(default_factory=list)
    resistance_levels: list[float] = Field(default_factory=list)
    risk_level: Literal["low", "medium", "high"] = "high"
    trading_implication: str = "指数数据不足，降低交易积极性。"
    confidence: float = 0.0


class NewsOutput(BaseModel):
    sentiment: Literal["positive", "neutral", "negative", "unknown"] = "unknown"
    important_events: list[str] = Field(default_factory=list)
    risk_events: list[str] = Field(default_factory=list)
    impact_score: int = 0
    trading_implication: str = ""
    data_status: Literal["real", "mock", "cache", "unavailable"] = "unavailable"
    source: str = ""
    updated_at: Optional[str] = None
    has_announcements: bool = False
    confidence: float = 0.0


class PositionPlan(BaseModel):
    initial_position: str = ""
    max_position: str = ""


class SellPlan(BaseModel):
    reduce_zone: list[float] = Field(default_factory=list)
    stop_loss: Optional[float] = None


class StrategyOutput(BaseModel):
    period: str = "短线"
    risk_preference: str = "平衡"
    decision: Literal["conditional_buy", "hold", "avoid", "wait", "data_insufficient"] = "data_insufficient"
    summary: str = ""
    buy_conditions: list[str] = Field(default_factory=list)
    avoid_conditions: list[str] = Field(default_factory=list)
    position_plan: PositionPlan = Field(default_factory=PositionPlan)
    sell_plan: SellPlan = Field(default_factory=SellPlan)
    target: list[float] = Field(default_factory=list)
    scenarios: dict[str, str] = Field(default_factory=lambda: {"strong": "", "neutral": "", "weak": ""})
    period_note: str = ""
    risk_profile_note: str = ""
    confidence: float = 0.0


class RiskOutput(BaseModel):
    risk_level: Literal["low", "medium", "high"] = "high"
    risk_flags: list[str] = Field(default_factory=list)
    revised_decision: str = ""
    revised_position: str = ""
    invalid_conditions: list[str] = Field(default_factory=list)
    risk_profile_note: str = ""
    final_warning: str = ""
