from datetime import datetime
from pydantic import BaseModel, Field
from schemas.agent_outputs import IndexOutput, NewsOutput, RiskOutput, StrategyOutput, TechnicalOutput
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
    agents: AgentBundle
    report_text: str
    created_at: datetime = Field(default_factory=datetime.now)

