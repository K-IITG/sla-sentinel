"""Idempotent validation and loading of generated, JSONL and CSV telemetry."""

from __future__ import annotations

import csv
import hashlib
import json
import tempfile
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import duckdb
from pydantic import ValidationError

from packet_sla_audit.contracts import TelemetryEvent, canonical_json

SCHEMA_PATH = Path(__file__).resolve().parents[2] / "sql" / "schema.sql"

EVENT_FIELDS: tuple[str, ...] = tuple(TelemetryEvent.model_fields)
DOMAIN_ERRORS = {
    "clock_skew",
    "negative_delay",
    "below_physical_floor",
    "serialization_mismatch",
    "inconsistent_hop",
    "inconsistent_drop",
    "missing_delay",
}


@dataclass(frozen=True)
class RawRecord:
    line_no: int
    payload: dict[str, Any] | None
    raw_text: str
    strict: bool
    parse_error: str | None = None


@dataclass
class IngestStats:
    read: int = 0
    inserted: int = 0
    duplicates_ignored: int = 0
    quarantined_new: int = 0


def connect(database: str = ":memory:") -> duckdb.DuckDBPyConnection:
    # One thread keeps floating-point aggregation order, and so output, stable.
    con = duckdb.connect(database, config={"threads": 1})
    con.execute(SCHEMA_PATH.read_text(encoding="utf-8"))
    return con


def records_from_rows(rows: Iterable[dict[str, Any]]) -> Iterator[RawRecord]:
    for line_no, row in enumerate(rows, start=1):
        yield RawRecord(line_no, row, "", strict=True)


def records_from_file(path: Path) -> Iterator[RawRecord]:
    suffix = path.suffix.lower()
    if suffix == ".jsonl":
        with path.open(encoding="utf-8", errors="replace") as handle:
            for line_no, line in enumerate(handle, start=1):
                text = line.rstrip("\r\n")
                if not text.strip():
                    continue
                try:
                    payload = json.loads(text)
                    if not isinstance(payload, dict):
                        raise ValueError("line is not a JSON object")
                except ValueError as exc:
                    yield RawRecord(line_no, None, text, True, str(exc))
                else:
                    yield RawRecord(line_no, payload, text, strict=True)
    elif suffix == ".csv":
        with path.open(encoding="utf-8-sig", errors="replace", newline="") as handle:
            for line_no, row in enumerate(csv.DictReader(handle), start=2):
                text = json.dumps(row, sort_keys=True, default=str)
                if None in row or any(value is None for value in row.values()):
                    yield RawRecord(line_no, None, text, False, "wrong number of CSV columns")
                else:
                    payload = {k: (v if v != "" else None) for k, v in row.items()}
                    yield RawRecord(line_no, payload, text, strict=False)
    else:
        raise ValueError(f"unsupported telemetry file type: {path.suffix!r} (use .csv or .jsonl)")


def _classify(exc: ValidationError) -> tuple[str, str]:
    errors = exc.errors(include_url=False, include_input=False)
    first = errors[0]
    code = first["type"] if first["type"] in DOMAIN_ERRORS else "schema_violation"
    detail = "; ".join(
        f"{'.'.join(str(p) for p in e['loc']) or 'event'}: {e['msg']}" for e in errors[:4]
    )
    return code, detail


def load(
    con: duckdb.DuckDBPyConnection,
    scenario_id: str,
    records: Iterable[RawRecord],
    source: str,
) -> IngestStats:
    """Validate records and INSERT OR IGNORE them; bad rows go to quarantine."""
    stats = IngestStats()
    with tempfile.TemporaryDirectory() as tmp:
        good_path, bad_path = Path(tmp) / "good.csv", Path(tmp) / "bad.csv"
        with (
            good_path.open("w", encoding="utf-8", newline="") as good_file,
            bad_path.open("w", encoding="utf-8", newline="") as bad_file,
        ):
            good, bad = csv.writer(good_file), csv.writer(bad_file)

            def reject(record: RawRecord, code: str, detail: str) -> None:
                raw = record.raw_text or json.dumps(record.payload, sort_keys=True, default=str)
                qid = hashlib.sha256(raw.encode("utf-8", "replace")).hexdigest()
                bad.writerow([scenario_id, qid, source, record.line_no, code, detail, raw])

            for record in records:
                stats.read += 1
                if record.payload is None:
                    reject(record, "malformed_record", record.parse_error or "unparseable")
                    continue
                try:
                    event = TelemetryEvent.model_validate(record.payload, strict=record.strict)
                except ValidationError as exc:
                    reject(record, *_classify(exc))
                    continue
                if event.scenario_id != scenario_id:
                    reject(record, "scenario_mismatch", f"row belongs to {event.scenario_id}")
                    continue
                values = [getattr(event, name) for name in EVENT_FIELDS]
                digest = hashlib.sha256(canonical_json(values).encode()).hexdigest()
                good.writerow([record.line_no, *values, digest])

        _merge(con, good_path, bad_path, source, stats)
    return stats


def _columns_sql(columns: dict[str, str]) -> str:
    return "{" + ", ".join(f"'{k}': '{v}'" for k, v in columns.items()) + "}"


def _merge(
    con: duckdb.DuckDBPyConnection,
    good_path: Path,
    bad_path: Path,
    source: str,
    stats: IngestStats,
) -> None:
    types = {
        row[0]: row[1]
        for row in con.execute("DESCRIBE telemetry_events").fetchall()
    }
    staging = {"line_no": "BIGINT", **{n: types[n] for n in EVENT_FIELDS}, "row_sha256": "VARCHAR"}
    quarantine = {
        "scenario_id": "VARCHAR",
        "quarantine_id": "VARCHAR",
        "source": "VARCHAR",
        "line_no": "BIGINT",
        "reason_code": "VARCHAR",
        "detail": "VARCHAR",
        "raw_payload": "VARCHAR",
    }
    read = (
        "read_csv(?, header=false, delim=',', quote='\"', escape='\"', nullstr='', "
        "auto_detect=false, max_line_size=4194304, columns={cols})"
    )
    names = ", ".join([*EVENT_FIELDS, "row_sha256"])
    con.execute("BEGIN")
    try:
        before_q = _count(con, "quarantine_events")
        if bad_path.stat().st_size:
            con.execute(
                "INSERT OR IGNORE INTO quarantine_events SELECT * FROM "
                + read.format(cols=_columns_sql(quarantine)),
                [str(bad_path)],
            )
        if good_path.stat().st_size:
            con.execute(
                "CREATE OR REPLACE TEMP TABLE staging AS SELECT * FROM "
                + read.format(cols=_columns_sql(staging)),
                [str(good_path)],
            )
            # Same event_id with different content is a data fault, not a replay.
            con.execute(
                """
                CREATE OR REPLACE TEMP TABLE ranked AS
                WITH firsts AS (
                    SELECT scenario_id, event_id, arg_min(row_sha256, line_no) AS first_sha
                    FROM staging GROUP BY ALL
                )
                SELECT s.*, coalesce(t.row_sha256, f.first_sha) AS canonical_sha
                FROM staging s
                JOIN firsts f USING (scenario_id, event_id)
                LEFT JOIN telemetry_events t USING (scenario_id, event_id)
                """
            )
            con.execute(
                """
                INSERT OR IGNORE INTO quarantine_events
                SELECT scenario_id, row_sha256, ?, min(line_no), 'conflicting_duplicate',
                       'event_id reused with different content', any_value(event_id)
                FROM ranked WHERE row_sha256 <> canonical_sha
                GROUP BY scenario_id, row_sha256
                """,
                [source],
            )
            before = _count(con, "telemetry_events")
            con.execute(
                f"INSERT OR IGNORE INTO telemetry_events ({names}) "
                f"SELECT {names} FROM ranked WHERE row_sha256 = canonical_sha "
                "QUALIFY row_number() OVER (PARTITION BY scenario_id, event_id "
                "ORDER BY line_no) = 1"
            )
            stats.inserted = _count(con, "telemetry_events") - before
            matching = con.execute(
                "SELECT count(*) FROM ranked WHERE row_sha256 = canonical_sha"
            ).fetchone()
            stats.duplicates_ignored = (matching[0] if matching else 0) - stats.inserted
            con.execute("DROP TABLE ranked")
            con.execute("DROP TABLE staging")
        stats.quarantined_new = _count(con, "quarantine_events") - before_q
        con.execute("COMMIT")
    except Exception:
        con.execute("ROLLBACK")
        raise


def _count(con: duckdb.DuckDBPyConnection, table: str) -> int:
    row = con.execute(f"SELECT count(*) FROM {table}").fetchone()
    return int(row[0]) if row else 0
