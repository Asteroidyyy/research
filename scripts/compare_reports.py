import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from storage.report_repository import ReportRepository


def main() -> None:
    parser = argparse.ArgumentParser(description="比较同一股票最近两次研究报告。")
    parser.add_argument("--stock", required=True, help="股票代码")
    args = parser.parse_args()

    rows = ReportRepository().list_by_stock(args.stock, 2)
    if len(rows) < 2:
        print(f"{args.stock} 不足两份报告，无法比较。")
        return

    current, previous = [_extract(row) for row in rows]
    headers = ["report_id", "created_at", "decision", "risk_level", "latest_close", "technical_rating", "selected_index", "main_risk_flags"]
    print("\t".join(headers))
    for item in (current, previous):
        print("\t".join(str(item.get(header, "")) for header in headers))

    print("\n变化说明")
    _print_change("decision", current, previous)
    _print_change("risk_level", current, previous)
    _print_change("technical_rating", current, previous)
    close_change = _pct_change(current.get("latest_close"), previous.get("latest_close"))
    print(f"latest_close 变化：{close_change}" if close_change is not None else "latest_close 变化：无法计算")


def _extract(row: dict) -> dict:
    metadata = _load_metadata(row.get("metadata_json", "{}"))
    agents = metadata.get("agents", {})
    technical = agents.get("technical", {})
    strategy = agents.get("strategy", {})
    risk = agents.get("risk", {})
    return {
        "report_id": row.get("id"),
        "created_at": row.get("created_at"),
        "decision": strategy.get("decision", ""),
        "risk_level": risk.get("risk_level", ""),
        "latest_close": metadata.get("latest_close") or technical.get("latest_close"),
        "technical_rating": technical.get("technical_rating", ""),
        "selected_index": f"{metadata.get('selected_index_name', '')} {metadata.get('selected_index_code', '')}".strip(),
        "main_risk_flags": "; ".join(risk.get("risk_flags", [])[:3]),
    }


def _print_change(key: str, current: dict, previous: dict) -> None:
    before = previous.get(key)
    after = current.get(key)
    print(f"{key}：{'无变化' if before == after else f'{before} -> {after}'}")


def _pct_change(current, previous) -> str | None:
    try:
        current_value = float(current)
        previous_value = float(previous)
    except (TypeError, ValueError):
        return None
    if previous_value == 0:
        return None
    return f"{(current_value - previous_value) / previous_value * 100:.2f}%"


def _load_metadata(raw: str) -> dict:
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {}


if __name__ == "__main__":
    main()
