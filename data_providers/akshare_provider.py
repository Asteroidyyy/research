from datetime import datetime
import pandas as pd


class AkshareProvider:
    source = "akshare"

    def _ak(self):
        import akshare as ak
        return ak

    def fetch_stock_daily(self, symbol: str) -> pd.DataFrame:
        ak = self._ak()
        raw = ak.stock_zh_a_hist(symbol=symbol, period="daily", adjust="qfq")
        return self._normalize(raw)

    def fetch_index_daily(self, symbol: str) -> pd.DataFrame:
        ak = self._ak()
        if symbol.startswith(("000", "688")):
            ak_symbol = f"sh{symbol}"
        elif symbol.startswith("399"):
            ak_symbol = f"sz{symbol}"
        else:
            ak_symbol = symbol
        raw = ak.stock_zh_index_daily_em(symbol=ak_symbol)
        return self._normalize(raw)

    def _normalize(self, raw: pd.DataFrame) -> pd.DataFrame:
        if raw is None or raw.empty:
            return pd.DataFrame()
        df = raw.copy()
        rename = {
            "日期": "trade_date",
            "date": "trade_date",
            "开盘": "open",
            "open": "open",
            "最高": "high",
            "high": "high",
            "最低": "low",
            "low": "low",
            "收盘": "close",
            "close": "close",
            "成交量": "volume",
            "volume": "volume",
            "成交额": "amount",
            "amount": "amount",
        }
        df = df.rename(columns={k: v for k, v in rename.items() if k in df.columns})
        required = ["trade_date", "open", "high", "low", "close", "volume"]
        missing = [col for col in required if col not in df.columns]
        if missing:
            raise ValueError(f"AkShare 返回字段缺失: {missing}")
        if "amount" not in df.columns:
            df["amount"] = None
        df = df[["trade_date", "open", "high", "low", "close", "volume", "amount"]].copy()
        df["trade_date"] = pd.to_datetime(df["trade_date"]).dt.strftime("%Y-%m-%d")
        for col in ["open", "high", "low", "close", "volume", "amount"]:
            df[col] = pd.to_numeric(df[col], errors="coerce")
        df["updated_at"] = datetime.now().isoformat(timespec="seconds")
        return df.dropna(subset=["open", "high", "low", "close"]).sort_values("trade_date")
