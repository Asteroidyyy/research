import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from storage.report_repository import ReportRepository


def main() -> None:
    parser = argparse.ArgumentParser(description="列出最近保存的研究报告。")
    parser.add_argument("--stock", help="按股票代码过滤")
    parser.add_argument("-n", "--limit", type=int, default=10, help="返回条数，默认 10")
    args = parser.parse_args()

    repo = ReportRepository()
    rows = repo.list_by_stock(args.stock, args.limit) if args.stock else repo.list_recent(args.limit)
    print("id\tcreated_at\tstock_code\tstock_name\tquery\tdecision\trisk_level")
    for row in rows:
        metadata = _load_metadata(row.get("metadata_json", "{}"))
        agents = metadata.get("agents", {})
        strategy = agents.get("strategy", {})
        risk = agents.get("risk", {})
        print(
            "\t".join(
                [
                    str(row.get("id", "")),
                    str(row.get("created_at", "")),
                    str(row.get("stock_code", "")),
                    str(row.get("stock_name", "")),
                    str(row.get("query", "")).replace("\t", " "),
                    str(strategy.get("decision", "")),
                    str(risk.get("risk_level", "")),
                ]
            )
        )


def _load_metadata(raw: str) -> dict:
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {}


if __name__ == "__main__":
    main()
