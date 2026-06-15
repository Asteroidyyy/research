STOCK_NAME_TO_CODE = {
    "润泽科技": "300442",
    "立讯精密": "002475",
    "澜起科技": "688008",
    "东方电气": "600875",
    "紫金矿业": "601899",
    "盐湖股份": "000792",
}

STOCK_CODE_TO_NAME = {code: name for name, code in STOCK_NAME_TO_CODE.items()}


def normalize_stock_code(value: str | None) -> str | None:
    if not value:
        return None
    digits = "".join(ch for ch in value if ch.isdigit())
    if len(digits) == 6:
        return digits
    return None


def resolve_stock(text: str, explicit_code: str | None = None) -> tuple[str | None, str | None]:
    code = normalize_stock_code(explicit_code) or normalize_stock_code(text)
    if code:
        return code, STOCK_CODE_TO_NAME.get(code)
    for name, mapped_code in STOCK_NAME_TO_CODE.items():
        if name in text:
            return mapped_code, name
    return None, None

