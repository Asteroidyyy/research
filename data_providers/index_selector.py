DEFAULT_INDEX = {"code": "000001", "name": "上证指数"}


def select_reference_index(stock_code: str) -> dict[str, str]:
    code = (stock_code or "").strip()
    if code.startswith("300"):
        return {"code": "399006", "name": "创业板指"}
    if code.startswith("688"):
        return {"code": "000688", "name": "科创50"}
    if code.startswith(("600", "601", "603", "605")):
        return DEFAULT_INDEX
    if code.startswith(("000", "001", "002", "003")):
        return {"code": "000300", "name": "沪深300"}
    return DEFAULT_INDEX
