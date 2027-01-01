from __future__ import annotations

import csv
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from packet_sla_audit import acceptance, api, budget, cli, generator, ingest
from packet_sla_audit.contracts import AcceptanceReport, Verdict

SMALL = {"windows": 3, "packets_per_window": 200}
POLICY = acceptance.load_policy(cli.DEFAULT_POLICY)
EXPECTED = {
    "clean_handover": Verdict.PASS,
    "ef_starvation": Verdict.FAIL,
    "clock_skew_flap": Verdict.CONDITIONAL_PASS,
    "borderline_hysteresis": Verdict.PASS,
}


@pytest.fixture(scope="module")
def reports_dir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    out = tmp_path_factory.mktemp("reports")
    for scenario_id in EXPECTED:
        cli.run_scenario(scenario_id, reports_dir=out)
    return out


def read(reports_dir: Path, scenario_id: str) -> AcceptanceReport:
    return cli._read_report(reports_dir, scenario_id)


def small_rows(scenario_id: str = "clean_handover") -> list[dict[str, Any]]:
    return list(generator.generate(scenario_id, **SMALL))


def load_rows(con: Any, rows: list[dict[str, Any]]) -> ingest.IngestStats:
    return ingest.load(con, "clean_handover", ingest.records_from_rows(rows), "test")


@pytest.mark.parametrize("scenario_id", EXPECTED)
def test_scenario_verdicts(reports_dir: Path, scenario_id: str) -> None:
    assert read(reports_dir, scenario_id).verdict == EXPECTED[scenario_id]


def test_starvation_is_localised(reports_dir: Path) -> None:
    report = read(reports_dir, "ef_starvation")
    starved = [b for b in report.breaches if b.metric == "qos_starvation_queue_depth"]
    assert {(b.path_id, b.hop_seq, b.dscp_class) for b in starved} == {
        ("POP-BOM-LON-01", 1, "EF"),
        ("POP-BOM-LON-01", 1, "AF41"),
    }
    assert all(b.window_count == 4 for b in starved)
    assert report.qos_starvation_windows == 8


def test_clock_steps_are_quarantined(reports_dir: Path) -> None:
    report = read(reports_dir, "clock_skew_flap")
    assert set(report.quarantine_by_reason) == {"clock_skew"}
    assert report.quarantined_events > 0 and not report.breaches


def test_idempotent_reingestion() -> None:
    con = ingest.connect()
    rows = small_rows()
    first, second = load_rows(con, rows), load_rows(con, rows)
    assert first.inserted == len(rows)
    assert second.inserted == 0 and second.duplicates_ignored == len(rows)
    assert second.quarantined_new == 0


def test_conflicting_duplicate_is_quarantined() -> None:
    con = ingest.connect()
    row = small_rows()[0]
    changed = {**row, "queue_depth_pkts": row["queue_depth_pkts"] + 1}
    stats = load_rows(con, [row, changed])
    assert (stats.inserted, stats.quarantined_new) == (1, 1)
    assert load_rows(con, [changed]).quarantined_new == 0


@pytest.mark.parametrize(
    ("patch", "reason"),
    [
        ({"clock_skew_ms": 251.0}, "clock_skew"),
        ({"clock_skew_ms": -900.0}, "clock_skew"),
        ({"delay_ms": -1.0}, "negative_delay"),
        ({"delay_ms": 0.5}, "below_physical_floor"),
        ({"propagation_ms": 1.0}, "below_physical_floor"),
        ({"serialization_ms": 5.0}, "serialization_mismatch"),
        ({"dscp_class": "CS7"}, "schema_violation"),
        ({"delay_ms": float("nan")}, "schema_violation"),
        ({"scenario_id": "other"}, "scenario_mismatch"),
    ],
)
def test_invalid_rows_are_quarantined(patch: dict[str, Any], reason: str) -> None:
    con = ingest.connect()
    stats = load_rows(con, [{**small_rows()[0], **patch}])
    assert (stats.inserted, stats.quarantined_new) == (0, 1)
    assert con.execute("SELECT reason_code FROM quarantine_events").fetchone() == (reason,)


def test_skew_limit_is_inclusive() -> None:
    con = ingest.connect()
    assert load_rows(con, [{**small_rows()[0], "clock_skew_ms": 250.0}]).inserted == 1


def test_jsonl_and_csv_files(tmp_path: Path) -> None:
    rows = small_rows()[:50]
    jsonl = tmp_path / "t.jsonl"
    jsonl.write_text(
        "\n".join([*(json.dumps(r) for r in rows), "{not json", "[1]"]) + "\n",
        encoding="utf-8",
    )
    table = tmp_path / "t.csv"
    with table.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
        handle.write("too,few,columns\n")
    con = ingest.connect()
    first = ingest.load(con, "clean_handover", ingest.records_from_file(jsonl), "jsonl")
    assert (first.inserted, first.quarantined_new) == (50, 2)
    # The same observations in CSV form hash identically, so they are replays.
    second = ingest.load(con, "clean_handover", ingest.records_from_file(table), "csv")
    assert (second.inserted, second.duplicates_ignored, second.quarantined_new) == (0, 50, 1)


def test_find_runs_needs_adjacency() -> None:
    runs = acceptance.find_runs([(0, 1), (30, 1), (90, 1)], 30)
    assert [len(run) for run in runs] == [2, 1]


def test_hysteresis_debounces(reports_dir: Path, tmp_path: Path) -> None:
    report = read(reports_dir, "borderline_hysteresis")
    assert not report.breaches
    runs = {b.window_count for b in report.transients if b.metric == "p999_excess_ms"}
    assert runs == {1, 2}
    # Same telemetry, stricter debounce settings: the verdict must follow the policy.
    for required, expected in ((2, Verdict.FAIL), (1, Verdict.FAIL)):
        policy = tmp_path / f"p{required}.yaml"
        policy.write_text(
            cli.DEFAULT_POLICY.read_text().replace(
                "\nconsecutive_windows: 3", f"\nconsecutive_windows: {required}"
            )
        )
        result = cli.run_scenario("borderline_hysteresis", policy, tmp_path / str(required))
        assert result.verdict == expected
        assert result.policy_sha256 != report.policy_sha256


def test_reports_are_deterministic(reports_dir: Path, tmp_path: Path) -> None:
    cli.run_scenario("ef_starvation", reports_dir=tmp_path)
    for name in ("acceptance_report.json", "handover_pack.md"):
        assert (tmp_path / "ef_starvation" / name).read_bytes() == (
            reports_dir / "ef_starvation" / name
        ).read_bytes()
    report = read(tmp_path, "ef_starvation")
    assert report.report_sha256 == report.compute_digest()


def test_evidence_query_reproduces_table() -> None:
    con = ingest.connect()
    load_rows(con, small_rows())
    budget.compute_windows(con, "clean_handover", POLICY.window_seconds)
    report = acceptance.evaluate(con, "clean_handover", POLICY)
    rows = con.execute(acceptance.evidence_query("clean_handover", POLICY)).fetchall()
    assert rows == [tuple(w.values()) for w in report.worst_windows]
    # Thin windows can never produce an unqualified PASS.
    assert report.verdict == Verdict.CONDITIONAL_PASS


def test_empty_input_and_missing_class_fail() -> None:
    con = ingest.connect()
    assert acceptance.evaluate(con, "clean_handover", POLICY).verdict == Verdict.FAIL
    load_rows(con, [r for r in small_rows() if r["dscp_class"] != "EF"])
    budget.compute_windows(con, "clean_handover", POLICY.window_seconds)
    report = acceptance.evaluate(con, "clean_handover", POLICY)
    assert report.verdict == Verdict.FAIL
    assert "missing evidence" in report.verdict_reasons[0]


@pytest.fixture
def client(reports_dir: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setattr(api, "REPORTS_DIR", reports_dir.resolve())
    monkeypatch.delenv("DATABASE_URL", raising=False)
    return TestClient(api.app)


def test_api_routes(client: TestClient) -> None:
    assert client.get("/health").json() == {"status": "ok"}
    page = client.get("/")
    assert page.status_code == 200 and all(s in page.text for s in EXPECTED)
    assert client.head("/").status_code == 200
    assert len(client.get("/scenarios").json()["scenarios"]) == 4
    assert client.get("/reports/ef_starvation").json()["verdict"] == "FAIL"
    handover = client.get("/reports/ef_starvation/handover")
    assert handover.headers["content-type"].startswith("text/markdown")
    delta = client.get("/diff?base=clean_handover&target=ef_starvation").json()
    assert delta["verdict_changed"] and delta["breaches_added"]


@pytest.mark.parametrize(
    "url",
    [
        "/reports/nope",
        "/reports/nope/handover",
        "/reports/%2e%2e",
        "/reports/%2e%2e%2f%2e%2e%2fetc%2fpasswd",
        "/reports/..%5c..%5cwindows/handover",
        "/reports/%00",
        "/reports/EF_STARVATION",
        "/diff?base=../../etc&target=clean_handover",
    ],
)
def test_api_rejects_traversal_and_unknown(client: TestClient, url: str) -> None:
    assert client.get(url).status_code == 404


def test_unreachable_database_degrades(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql://nobody@127.0.0.1:1/none")
    assert client.get("/").status_code == 200
    assert client.get("/reports/nope").status_code == 404


def test_web_import_is_isolated() -> None:
    code = (
        "import sys, packet_sla_audit.api;"
        "bad={'duckdb','polars','yaml','pytest'} & set(sys.modules);"
        "sys.exit(f'leaked: {bad}' if bad else 0)"
    )
    subprocess.run([sys.executable, "-c", code], cwd=cli.ROOT / "src", check=True)
