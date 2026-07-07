from datetime import datetime
from pydantic import BaseModel, Field
from schemas.agent_outputs import IndexOutput, NewsOutput, RiskOutput, StrategyOutput, TechnicalOutput
from schemas.data_quality import DataQualitySummary
from schemas.intent import UserIntent
from schemas.market import DataStatus


class AgentBundle(BaseModel):
    technical: TechnicalOutput
    index: IndexOutput
    news: NewsOutput
    strategy: StrategyOutput
    risk: RiskOutput


class FinalReport(BaseModel):
    intent: UserIntent
    stock_data_status: DataStatus
    index_data_status: DataStatus
    news_source: str
    news_updated_at: datetime
    news_status: str = ""
    selected_index_code: str | None = None
    selected_index_name: str | None = None
    latest_close: float | None = None
    latest_trade_date: str | None = None
    data_quality: DataQualitySummary = Field(default_factory=DataQualitySummary)
    agents: AgentBundle
    report_text: str
    rule_report_text: str | None = None
    llm_enabled: bool = False
    llm_success: bool = False
    llm_warning: str = ""
    created_at: datetime = Field(default_factory=datetime.now)
