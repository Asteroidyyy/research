import json
from typing import Any
from storage.db import get_connection
from schemas.report import FinalReport


class ReportRepository:
    def save(self, report: FinalReport) -> int:
        metadata: dict[str, Any] = report.model_dump(mode="json", exclude={"report_text"})
        with get_connection() as conn:
            cur = conn.execute(
                """
                INSERT INTO reports (stock_code, stock_name, query, report_text, metadata_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    report.intent.stock_code,
                    report.intent.stock_name,
                    report.intent.query,
                    report.report_text,
                    json.dumps(metadata, ensure_ascii=False),
                    report.created_at.isoformat(timespec="seconds"),
                ),
            )
            return int(cur.lastrowid)

    def list_recent(self, limit: int = 20) -> list[dict[str, Any]]:
        with get_connection() as conn:
            rows = conn.execute(
                "SELECT * FROM reports ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [dict(row) for row in rows]

    def list_by_stock(self, stock_code: str, limit: int = 20) -> list[dict[str, Any]]:
        with get_connection() as conn:
            rows = conn.execute(
                "SELECT * FROM reports WHERE stock_code = ? ORDER BY created_at DESC LIMIT ?",
                (stock_code, limit),
            ).fetchall()
        return [dict(row) for row in rows]

    def get_latest_by_stock(self, stock_code: str) -> dict[str, Any] | None:
        rows = self.list_by_stock(stock_code, 1)
        return rows[0] if rows else None
