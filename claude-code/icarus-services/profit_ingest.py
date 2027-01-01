"""Ingest sanitized daily paper-profit exports (schema
icarus.daily-paper-profit.v1) produced by exporter/export_daily_profit.py
on Dà's laptop into a private repo.

Kept separate from app.py so the existing profit monitor only gains a small
local-file branch. Aggregate-only data; validates the schema and the
paper-only flags before trusting any number. Never invents rows.
"""
import json
from pathlib import Path

SCHEMA = "icarus.daily-paper-profit.v1"


def resolve_export_file(path):
    """Accept a JSON file or a directory containing latest.json."""
    p = Path(path).expanduser()
    if p.is_dir():
        candidate = p / "latest.json"
        if not candidate.is_file():
            raise ValueError(f"no latest.json in directory {p}")
        return candidate
    if p.is_file():
        return p
    raise ValueError(f"profit export path does not exist: {p}")


def parse_daily_profit_payload(data):
    """Validate an export payload; return [(date_utc, realized_pnl), ...]."""
    if not isinstance(data, dict):
        raise ValueError("profit export is not a JSON object")
    if data.get("schema") != SCHEMA:
        raise ValueError(f"unexpected profit export schema: {data.get('schema')!r}")
    if data.get("paper_only") is not True:
        raise ValueError("profit export does not assert paper_only=true; refusing")
    if data.get("execution_authorized") is not False:
        raise ValueError("profit export does not assert execution_authorized=false; refusing")
    daily = data.get("daily_realized_utc")
    if not isinstance(daily, list) or not daily:
        raise ValueError("profit export has no daily_realized_utc rows")
    rows = []
    for entry in daily:
        if not isinstance(entry, dict):
            raise ValueError("daily_realized_utc entry is not an object")
        date = entry.get("date_utc")
        pnl = entry.get("realized_pnl")
        if not isinstance(date, str) or len(date) != 10:
            raise ValueError("daily_realized_utc entry has bad/missing date_utc")
        if isinstance(pnl, bool) or not isinstance(pnl, (int, float)):
            raise ValueError("daily_realized_utc entry has bad/missing realized_pnl")
        rows.append((date, float(pnl)))
    rows.sort()
    return rows


def read_local_profit_export(path):
    """Read a local export file/dir. Returns (rows, meta_dict)."""
    export_file = resolve_export_file(path)
    data = json.loads(export_file.read_text(encoding="utf-8"))
    rows = parse_daily_profit_payload(data)
    meta = {
        "source_file": str(export_file),
        "as_of_utc": data.get("as_of_utc"),
        "date_local": data.get("date_local"),
        "epoch_total_pnl": data.get("epoch_total_pnl"),
        "equity": data.get("equity"),
    }
    return rows, meta
