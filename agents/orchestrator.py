from data_providers.stock_mapping import resolve_stock
from schemas.intent import UserIntent


class OrchestratorAgent:
    def parse(self, query: str, stock_code: str | None = None, period: str = "短线", risk_preference: str = "平衡") -> UserIntent:
        code, name = resolve_stock(query, stock_code)
        if not code:
            return UserIntent(
                query=query,
                period=period,
                risk_preference=risk_preference,
                status="unrecognized_stock",
                message="无法识别股票，请输入 6 位股票代码或内置股票名称。",
            )
        return UserIntent(query=query, stock_code=code, stock_name=name, period=period, risk_preference=risk_preference)

