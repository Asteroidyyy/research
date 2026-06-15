from data_providers.news_provider import NewsResult
from schemas.agent_outputs import NewsOutput


class NewsAgent:
    def analyze(self, news: NewsResult) -> NewsOutput:
        if news.data_status == "mock":
            return NewsOutput(
                sentiment="unknown",
                important_events=[item.title for item in news.items],
                risk_events=[],
                impact_score=0,
                trading_implication="新闻模块当前为占位数据，不能作为买卖依据。",
                data_status="mock",
                confidence=0.1,
            )
        if not news.items:
            return NewsOutput(trading_implication="未获取到新闻数据。", data_status="unavailable", confidence=0.0)
        return NewsOutput(
            sentiment="neutral",
            important_events=[item.title for item in news.items],
            impact_score=0,
            trading_implication="新闻影响暂按中性处理。",
            data_status="real",
            confidence=0.5,
        )

