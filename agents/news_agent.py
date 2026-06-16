from schemas.news import NewsItem, NewsResult
from schemas.agent_outputs import NewsOutput


NEGATIVE_KEYWORDS = ["减持", "解禁", "监管", "问询", "处罚", "诉讼", "亏损", "业绩下滑", "终止", "违约", "立案"]
POSITIVE_KEYWORDS = ["回购", "增持", "中标", "订单", "合同", "业绩增长", "预增", "分红", "并购", "重组", "股权激励", "战略合作"]
NEUTRAL_KEYWORDS = ["调研", "投资者关系", "日常经营", "董事会", "股东大会"]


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
            event = _classify_item(item)
            if not event:
                continue
            label, sentiment = event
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

        impact_score = min(5, negative_hits * 2 + positive_hits + (1 if has_announcements and important_events else 0))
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
    text = f"{item.title} {item.summary or ''}"
    for keyword in NEGATIVE_KEYWORDS:
        if keyword in text:
            return keyword, "negative"
    for keyword in POSITIVE_KEYWORDS:
        if keyword in text:
            return keyword, "positive"
    for keyword in NEUTRAL_KEYWORDS:
        if keyword in text:
            return keyword, "neutral"
    return None


def _time(value) -> str | None:
    return value.isoformat(timespec="seconds") if value else None
