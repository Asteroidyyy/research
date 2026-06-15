# AI 股票交易研究 Agent MVP

这是一个本地运行的交易研究辅助项目，用 Agent 工作流完成个股技术分析、指数环境分析、新闻占位分析、交易计划生成、风控检查和报告存储。

本项目不是投资建议系统，不预测确定涨跌，不接券商接口，不自动交易。输出仅用于交易研究辅助，所有计划必须结合数据状态、止损和风险提示自行判断。

## 安装

```bash
python -m venv .venv
source .venv/bin/activate  # Linux/macOS

# Windows:
# .venv\Scripts\activate

pip install -r requirements.txt
python scripts/init_db.py
streamlit run app.py
```

## 环境变量

复制 `.env.example` 为 `.env` 后可调整：

- `DATABASE_PATH`: SQLite 数据库路径，默认 `data/cache/stock_research_agent.db`
- `MARKET_CACHE_TTL_HOURS`: 行情缓存有效期小时数，默认 12
- `DEFAULT_INDEX_CODE`: 默认指数代码，默认 `000001`

## 数据源

- 行情数据优先使用 AkShare。
- 如果 AkShare 拉取失败，会尝试读取 SQLite 旧缓存。
- 如果缓存也不存在，系统返回“数据不足”，不会伪造行情。
- 新闻模块第一版为占位 mock 数据，报告会明确标注“新闻模块当前为占位数据”。

## Git 工作流

建议按功能阶段提交：

1. `chore: initialize stock research agent project`
2. `feat: add storage schemas and local sqlite cache`
3. `feat: add market data and news providers`
4. `feat: add agent workflow skeleton`
5. `feat: add streamlit MVP analysis workflow`

每次提交前运行：

```bash
python -m pytest
```

## 当前 MVP 功能

- 解析用户问题中的股票代码或内置股票名称。
- 按需获取或读取缓存中的个股日 K 数据。
- 获取或读取缓存中的主要指数日 K 数据。
- 计算 MA、MACD、RSI、近 20/60 日高低点、成交量均值、简单支撑压力。
- 多 Agent 分工：任务调度、技术面、指数、新闻、策略、风控、报告。
- Streamlit 本地页面。
- SQLite 存储行情缓存和报告。

## 后续计划

- 第二版：板块轮动、资金流、基本面、研报目标价。
- 第三版：持仓管理、回测、历史相似行情、盘后复盘。

## 风险免责声明

市场有风险，交易需谨慎。本项目输出不构成任何证券投资建议、收益承诺或交易指令。用户需自行核验数据和结论，并承担交易风险。

