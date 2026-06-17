import pandas as pd


def announcement_df_sample() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "公告标题": "润泽科技关于股份回购的公告",
                "公告链接": "https://example.com/ann1",
                "公告日期": "2024-01-05",
                "source": "cninfo",
            },
            {
                "公告标题": "润泽科技股东大会通知",
                "公告链接": "https://example.com/ann2",
                "公告日期": "2024-01-03",
                "source": "cninfo",
            },
        ]
    )


def news_df_sample() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "新闻标题": "润泽科技签订重大订单合同",
                "新闻链接": "https://example.com/news1",
                "发布时间": "2024-01-06",
                "source": "eastmoney",
            },
            {
                "新闻标题": "无关公司发布行业动态",
                "新闻链接": "https://example.com/news2",
                "发布时间": "2024-01-07",
                "source": "eastmoney",
            },
        ]
    )


def bad_schema_sample() -> pd.DataFrame:
    return pd.DataFrame([{"foo": "bar"}])
