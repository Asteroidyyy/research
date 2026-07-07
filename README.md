# AI 股票交易研究 Agent MVP

这是一个本地运行的交易研究辅助项目，用 Agent 工作流完成个股技术分析、指数环境分析、新闻/公告分析、交易计划生成、风控检查和报告存储。

本项目不是投资建议系统，不预测确定涨跌，不接券商接口，不自动交易。输出仅用于交易研究辅助，所有计划必须结合数据状态、止损和风险提示自行判断。

## 安装

```bash
python -m venv .venv
source .venv/bin/activate  # Linux/macOS

# Windows:
# .venv\Scripts\activate

pip install -r requirements.txt
python scripts/init_db.py
python -m pytest
streamlit run app.py
```

推荐在干净环境中复现测试：

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
python -m pytest
```

如果当前开发环境遗留了 `.deps/` 目录，且 `.venv` 未安装 pytest，可作为兼容路径运行：

```bash
PYTHONPATH=.deps .venv/bin/python -m pytest
```

`.deps/` 不是推荐依赖方式；干净环境应通过 `pip install -r requirements-dev.txt` 安装依赖后直接使用 `python -m pytest` 和 `streamlit run app.py`。

## 环境变量

复制 `.env.example` 为 `.env` 后可调整：

- `DATABASE_PATH`: SQLite 数据库路径，默认 `data/cache/stock_research_agent.db`
- `MARKET_CACHE_TTL_HOURS`: 行情缓存有效期小时数，默认 12
- `DEFAULT_INDEX_CODE`: 默认指数代码，默认 `000001`
- `DEFAULT_INDEX_NAME`: 默认指数名称，默认 `上证指数`
- `WATCHLIST_PATH`: 自选股配置路径，默认 `config/watchlist.json`
- `USE_MOCK_NEWS`: 是否允许 mock 新闻，默认 `false`
- `NEWS_CACHE_TTL_HOURS`: 新闻/公告缓存新鲜度小时数，默认 6
- `NEWS_CACHE_DAYS`: 默认读取新闻缓存天数，默认 7
- `ANNOUNCEMENT_CACHE_DAYS`: 默认公告缓存天数，默认 30
- `USE_LLM`: 是否启用可选 LLM 解释层，默认 `false`
- `LLM_PROVIDER`、`LLM_BASE_URL`、`LLM_API_KEY`、`LLM_MODEL`: OpenAI-compatible LLM 配置

## 数据源

- 行情数据优先使用 AkShare。
- 如果 AkShare 拉取失败，会尝试读取 SQLite 旧缓存。
- 如果缓存也不存在，系统返回“数据不足”，不会伪造行情。
- 公告数据通过 AkShare 公告相关接口尝试获取，成功后写入 SQLite `news_items` 缓存。
- 个股新闻通过 AkShare 个股新闻相关接口尝试获取；第三方接口可能不稳定，字段和可用性以运行时为准。
- 如果真实公告/新闻获取失败，会优先读取 SQLite 缓存并标注 `data_status=cache`、`using_cache=True`。
- 如果真实公告/新闻获取失败且没有缓存，会返回 `data_status=unavailable`，报告会自动降级为谨慎判断。
- 只有设置 `USE_MOCK_NEWS=true` 时才允许返回 mock 新闻，且会明确标注 `data_status=mock`，不会伪装成真实新闻。
- 新闻/公告在写入 `news_items` 前会执行本地关键词分类，回写 `event_type`、`sentiment`、`impact_score`，UI 风险筛选、审计统计和报告使用同一口径。

旧缓存可执行回填：

```bash
python scripts/backfill_news_classification.py
python scripts/backfill_news_classification.py --stock 300442
```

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
- 根据股票代码选择参考指数：创业板、科创 50、上证指数或沪深 300，并在失败时降级到上证指数。
- 根据交易时段判断日 K 缓存新鲜度，并在报告中提示盘中/盘后/周末数据状态。
- 计算 MA、MACD、RSI、近 20/60 日高低点、成交量均值、简单支撑压力。
- 计算 ATR14、MA20 偏离、5/20 日收益和 20 日波动率。
- `period=短线` 更关注 MA5/MA10/MA20、RSI、ATR、5 日收益和波动率，止损更紧，仓位更轻。
- `period=中线` 更关注 MA20/MA60、20 日收益和 60 日压力，止损缓冲更宽，低于 MA60 时结论更谨慎。
- `risk_preference=保守/平衡/激进` 会影响初始仓位、最大仓位、新闻验证要求和高指数风险下的风控修正。
- 多 Agent 分工：任务调度、技术面、指数、新闻、策略、风控、报告。
- Streamlit 本地页面。
- SQLite 存储行情缓存和报告。
- `config/watchlist.json` 管理自选股和参考指数，支持批量刷新。
- 报告 metadata 保存意图、数据状态、Agent 输出、参考指数、最新收盘和最新交易日，便于复盘。

默认不启用真实 LLM。所有硬决策仍由本地规则版 Agent 生成。
新闻/公告源依赖第三方接口，可能出现 unavailable 或使用缓存；不可作为单独交易依据。

## 可选 LLM 解释层

LLM 解释层默认关闭：

```bash
USE_LLM=false
```

启用后仅用于新闻/公告摘要补充或最终报告润色。LLM 输入只能来自结构化 Agent 输出和新闻/公告摘要；LLM 不调用行情或新闻工具，不允许覆盖 `decision`、`stop_loss`、`buy_zone`、`risk_level`、`data_status`、`source`、`updated_at` 等硬字段。

如果 LLM 配置缺失、调用失败或返回 schema 非法，系统自动回退到规则版报告，并在 UI 中显示回退原因。

## 自选股配置

自选股配置位于：

```bash
config/watchlist.json
```

结构：

```json
{
  "stocks": [{"code": "300442", "name": "润泽科技"}],
  "indices": [{"code": "000001", "name": "上证指数"}]
}
```

如果配置文件不存在，系统会使用内置默认自选股。

## 数据刷新命令

```bash
# 刷新单只股票
python scripts/update_data.py 300442

# 刷新自选股
python scripts/update_data.py --watchlist

# 刷新指数
python scripts/update_data.py --indices

# 刷新自选股和指数
python scripts/update_data.py --all
```

每次刷新会输出 symbol、name、status、source、updated_at 和 rows。

## 报告查询命令

```bash
# 最近 10 条报告
python scripts/list_reports.py

# 指定股票报告
python scripts/list_reports.py --stock 300442
```

输出字段包括 id、created_at、stock_code、stock_name、query、decision 和 risk_level。

## 数据源审计

```bash
# 审计自选股行情、新闻/公告缓存和指数状态
python scripts/audit_data_sources.py

# 只审计指定股票
python scripts/audit_data_sources.py --stock 300442
```

输出字段包括 symbol、name、data_type、latest、updated_at、source、status 和 message。

## 报告历史对比

```bash
python scripts/compare_reports.py --stock 300442
```

比较同一股票最近两份报告，输出 decision、risk_level、latest_close、technical_rating、selected_index、主要风险标记，并给出变化说明。

## 后续计划

- 第二版：板块轮动、资金流、基本面、研报目标价。
- 第三版：持仓管理、回测、历史相似行情、盘后复盘。

## 风险免责声明

市场有风险，交易需谨慎。本项目输出不构成任何证券投资建议、收益承诺或交易指令。用户需自行核验数据和结论，并承担交易风险。
