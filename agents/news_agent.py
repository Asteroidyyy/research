from analysis.news_classifier import NEGATIVE_KEYWORDS, POSITIVE_KEYWORDS, NEUTRAL_KEYWORDS, classify_news_item
from schemas.news import NewsItem, NewsResult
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
                source=news.source,
                updated_at=_time(news.updated_at),
                confidence=0.1,
            )
        if news.data_status == "unavailable":
            return NewsOutput(
                trading_implication="未获取到真实新闻或公告数据，消息面未验证。",
                data_status="unavailable",
                source=news.source,
                updated_at=_time(news.updated_at),
                confidence=0.0,
            )
        if not news.items:
            return NewsOutput(
                trading_implication="未获取到新闻或公告条目。",
                data_status=news.data_status,
                source=news.source,
                updated_at=_time(news.updated_at),
                confidence=0.3 if news.data_status == "real" else 0.2,
            )

        important_events: list[str] = []
        risk_events: list[str] = []
        positive_hits = 0
        negative_hits = 0
        neutral_hits = 0
        has_announcements = any(item.is_announcement for item in news.items)

        for item in news.items:
            classified = classify_news_item(item)
            if not classified.event_type or classified.sentiment == "unknown":
                continue
            label = classified.event_type
            sentiment = classified.sentiment
            text = f"{'公告' if item.is_announcement else '新闻'}：{label} - {item.title}"
            important_events.append(text)
            if sentiment == "negative":
                risk_events.append(text)
                negative_hits += 1
            elif sentiment == "positive":
                positive_hits += 1
            else:
                neutral_hits += 1

        if negative_hits:
            sentiment = "negative"
        elif positive_hits and not negative_hits:
            sentiment = "positive"
        elif neutral_hits or important_events:
            sentiment = "neutral"
        else:
            sentiment = "unknown"

        classified_scores = [classify_news_item(item).impact_score for item in news.items]
        impact_score = min(5, max(classified_scores or [0], default=0) + negative_hits + (1 if positive_hits else 0))
        if risk_events and any(keyword in " ".join(risk_events) for keyword in ["减持", "解禁", "问询", "处罚", "监管"]):
            impact_score = max(impact_score, 4)

        status_text = "真实数据" if news.data_status == "real" else "缓存数据"
        return NewsOutput(
            sentiment=sentiment,
            important_events=important_events or [item.title for item in news.items[:5]],
            risk_events=risk_events,
            impact_score=impact_score,
            trading_implication=f"新闻/公告基于{status_text}识别事件影响，不直接作为买卖依据。",
            data_status=news.data_status,
            source=news.source,
            updated_at=_time(news.updated_at),
            has_announcements=has_announcements,
            confidence=0.65 if news.data_status == "real" else 0.45,
        )


def _classify_item(item: NewsItem) -> tuple[str, str] | None:
    classified = classify_news_item(item)
    if not classified.event_type or classified.sentiment == "unknown":
        return None
    return classified.event_type, classified.sentiment


def _time(value) -> str | None:
    return value.isoformat(timespec="seconds") if value else None
