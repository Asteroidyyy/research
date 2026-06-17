from pydantic import BaseModel, Field


class LLMEnhancement(BaseModel):
    report_text: str = Field(min_length=1)
    news_summary: str = ""
    warnings: list[str] = Field(default_factory=list)


class LLMResult(BaseModel):
    enabled: bool = False
    success: bool = False
    warning: str = ""
    enhancement: LLMEnhancement | None = None
