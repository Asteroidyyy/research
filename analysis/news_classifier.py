from schemas.news import NewsItem


NEGATIVE_KEYWORDS = ["减持", "解禁", "监管", "问询", "处罚", "诉讼", "亏损", "业绩下滑", "终止", "违约", "立案"]
POSITIVE_KEYWORDS = ["回购", "增持", "中标", "订单", "合同", "业绩增长", "预增", "分红", "并购", "重组", "股权激励", "战略合作"]
NEUTRAL_KEYWORDS = ["调研", "投资者关系", "日常经营", "董事会", "股东大会"]


def classify_news_item(item: NewsItem) -> NewsItem:
    label, sentiment = _classify_text(f"{item.title} {item.summary or ''}")
    impact_score = item.impact_score
    event_type = item.event_type

    if label:
        event_type = event_type or label
        if sentiment == "negative":
            impact_score = max(impact_score, 2)
            if label in {"减持", "解禁", "问询", "处罚", "监管"}:
                impact_score = max(impact_score, 4)
        elif sentiment == "positive":
            impact_score = max(impact_score, 1)
        else:
            impact_score = max(impact_score, 1)
    else:
        sentiment = item.sentiment if item.sentiment != "unknown" else "unknown"

    if item.is_announcement and label:
        impact_score = min(5, impact_score + 1)

    return item.model_copy(
        update={
            "event_type": event_type,
            "sentiment": sentiment,
            "impact_score": min(5, int(impact_score or 0)),
        }
    )


def classify_news_items(items: list[NewsItem]) -> list[NewsItem]:
    return [classify_news_item(item) for item in items]


def _classify_text(text: str) -> tuple[str | None, str]:
    for keyword in NEGATIVE_KEYWORDS:
        if keyword in text:
            return keyword, "negative"
    for keyword in POSITIVE_KEYWORDS:
        if keyword in text:
            return keyword, "positive"
    for keyword in NEUTRAL_KEYWORDS:
        if keyword in text:
            return keyword, "neutral"
    return None, "unknown"
