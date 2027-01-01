"""CPU-only benchmark: ingest throughput, window query latency, peak RSS."""

from __future__ import annotations

import json
import os
import platform
import resource
import statistics
import sys
import tempfile
import time
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from packet_sla_audit import budget, generator, ingest  # noqa: E402

SCENARIO = "clean_handover"
QUERY_RUNS = 5


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        telemetry = Path(tmp) / "telemetry.jsonl"
        total = 0
        started = time.perf_counter()
        with telemetry.open("w", encoding="utf-8") as handle:
            for row in generator.generate(SCENARIO):
                handle.write(json.dumps(row) + "\n")
                total += 1
        generate_s = time.perf_counter() - started

        con = ingest.connect()
        started = time.perf_counter()
        stats = ingest.load(con, SCENARIO, ingest.records_from_file(telemetry), "bench")
        ingest_s = time.perf_counter() - started

        started = time.perf_counter()
        ingest.load(con, SCENARIO, ingest.records_from_file(telemetry), "bench")
        replay_s = time.perf_counter() - started

    latencies: list[float] = []
    windows = 0
    for _ in range(QUERY_RUNS):
        started = time.perf_counter()
        windows = budget.compute_windows(con, SCENARIO, 30)
        latencies.append((time.perf_counter() - started) * 1000)
    con.close()

    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    peak_mib = peak / (1024 * 1024 if sys.platform == "darwin" else 1024)

    result = "\n".join(
        [
            "# CPU benchmark",
            "",
            "Measured on one machine; rerun on yours before quoting these figures.",
            "",
            f"- Host: {platform.system()} {platform.machine()}, {os.cpu_count()} CPUs",
            f"- Python {platform.python_version()}, DuckDB {duckdb.__version__} (1 thread)",
            "",
            "| Measure | Value |",
            "|---|---|",
            f"| Rows | {stats.inserted:,} |",
            f"| Generation to JSONL | {total / generate_s:,.0f} rows/s |",
            f"| Validated JSONL ingestion | {total / ingest_s:,.0f} rows/s |",
            f"| Idempotent replay | {total / replay_s:,.0f} rows/s |",
            f"| Window rows produced | {windows} |",
            f"| Window query, median of {QUERY_RUNS} | {statistics.median(latencies):,.0f} ms |",
            f"| Window query, worst of {QUERY_RUNS} | {max(latencies):,.0f} ms |",
            f"| Peak RSS of the whole run | {peak_mib:,.0f} MiB |",
            "",
        ]
    )
    (ROOT / "benchmarks" / "RESULTS.md").write_text(result, encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
