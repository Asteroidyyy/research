from datetime import datetime

from data_providers.news_filter import filter_relevant_news, sort_news_items
from schemas.news import NewsItem


def test_news_with_stock_name_is_kept():
    item = NewsItem(title="润泽科技签订订单", source="test")
    assert filter_relevant_news([item], "300442", "润泽科技") == [item]


def test_irrelevant_plain_news_is_filtered():
    item = NewsItem(title="无关公司新闻", source="test")
    assert filter_relevant_news([item], "300442", "润泽科技") == []


def test_stock_code_match_is_kept():
    item = NewsItem(title="300442 发布公告", source="test")
    assert filter_relevant_news([item], "300442", None) == [item]


def test_announcement_sorts_before_plain_news():
    announcement = NewsItem(title="公告", source="test", stock_code="300442", is_announcement=True, publish_time=datetime(2024, 1, 1))
    news = NewsItem(title="新闻", source="test", stock_code="300442", publish_time=datetime(2024, 1, 2))
    assert sort_news_items([news, announcement])[0] == announcement


def test_newer_publish_time_sorts_first_within_same_type():
    old = NewsItem(title="旧新闻", source="test", publish_time=datetime(2024, 1, 1))
    new = NewsItem(title="新新闻", source="test", publish_time=datetime(2024, 1, 2))
    assert sort_news_items([old, new])[0] == new


def test_missing_publish_time_sorts_last():
    missing = NewsItem(title="缺时间", source="test")
    dated = NewsItem(title="有时间", source="test", publish_time=datetime(2024, 1, 1))
    assert sort_news_items([missing, dated])[-1] == missing
