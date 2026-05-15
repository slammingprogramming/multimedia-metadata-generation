from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

from mmmeta.core.utils import write_csv


def export_json(path: Path, rows: list[dict[str, Any]]) -> Path:
    path.write_text(json.dumps(rows, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    return path


def export_ndjson(path: Path, rows: list[dict[str, Any]]) -> Path:
    payload = "\n".join(json.dumps(row, ensure_ascii=False, default=str) for row in rows)
    path.write_text(payload, encoding="utf-8")
    return path


def export_csv(path: Path, rows: list[dict[str, Any]]) -> Path:
    write_csv(path, rows)
    return path


def export_markdown(path: Path, rows: list[dict[str, Any]]) -> Path:
    lines = ["# MMMeta Export", ""]
    for row in rows:
        lines.append(f"## {row.get('path', row.get('asset_id', 'asset'))}")
        lines.append("")
        lines.append("```json")
        lines.append(json.dumps(row, indent=2, ensure_ascii=False, default=str))
        lines.append("```")
        lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def export_sqlite(path: Path, rows: list[dict[str, Any]]) -> Path:
    with sqlite3.connect(path) as connection:
        connection.execute("DROP TABLE IF EXISTS export_rows")
        connection.execute("CREATE TABLE export_rows(payload TEXT NOT NULL)")
        connection.executemany(
            "INSERT INTO export_rows(payload) VALUES (?)",
            [(json.dumps(row, ensure_ascii=False, default=str),) for row in rows],
        )
    return path


def export_parquet(path: Path, rows: list[dict[str, Any]]) -> Path:
    import pyarrow as pa
    import pyarrow.parquet as pq

    table = pa.Table.from_pylist(rows)
    pq.write_table(table, path)  # type: ignore[no-untyped-call]
    return path
