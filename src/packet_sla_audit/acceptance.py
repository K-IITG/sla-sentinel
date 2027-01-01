"""Policy evaluation, consecutive-window hysteresis and deterministic artifacts."""

from __future__ import annotations

import json
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb
import yaml

from packet_sla_audit.contracts import (
    AcceptanceReport,
    BreachRecord,
    SlaPolicy,
    Verdict,
    sha256_json,
)

# metric column -> threshold attribute
HOP_CHECKS = {
    "p999_excess_ms": "max_hop_p999_excess_ms",
    "ipdv_p99_abs_ms": "max_ipdv_p99_ms",
    "loss_ratio": "max_loss_ratio",
    "tail_loss_ratio": "max_tail_loss_ratio",
    "reorder_rate": "max_reorder_rate",
}
WORST_LIMIT = 10


def load_policy(path: Path) -> SlaPolicy:
    return SlaPolicy.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))


def policy_digest(policy: SlaPolicy) -> str:
    """Digest of the parsed policy, so comments and layout do not change it."""
    return sha256_json(policy.model_dump(mode="json"))


def _iso(us: int) -> str:
    return datetime.fromtimestamp(us / 1_000_000, tz=UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _rows(con: duckdb.DuckDBPyConnection, sql: str, params: list[Any]) -> list[dict[str, Any]]:
    cursor = con.execute(sql, params)
    names = [d[0] for d in cursor.description]
    return [dict(zip(names, row, strict=True)) for row in cursor.fetchall()]


def find_runs(
    exceeding: list[tuple[int, float]], window_us: int
) -> list[list[tuple[int, float]]]:
    """Group (window_start, value) pairs into runs of adjacent windows."""
    runs: list[list[tuple[int, float]]] = []
    for start, value in sorted(exceeding):
        if runs and start - runs[-1][-1][0] == window_us:
            runs[-1].append((start, value))
        else:
            runs.append([(start, value)])
    return runs


def _detect(
    hop_rows: list[dict[str, Any]], path_rows: list[dict[str, Any]], policy: SlaPolicy
) -> tuple[list[BreachRecord], int]:
    # (path, hop, class, metric, threshold, required windows) -> exceeding windows
    hits: dict[tuple[str, int | None, str, str, float, int], list[tuple[int, float]]]
    hits = defaultdict(list)
    for row in hop_rows:
        limits = policy.classes[row["dscp_class"]]
        scope = (row["path_id"], row["hop_seq"], row["dscp_class"])
        for metric, attribute in HOP_CHECKS.items():
            value, limit = row[metric], getattr(limits, attribute)
            if value is not None and value > limit:
                key = (*scope, metric, float(limit), policy.consecutive_windows)
                hits[key].append((row["window_start_us"], float(value)))
        depth_limit = limits.starvation_queue_depth
        if (
            depth_limit is not None
            and row["max_queue_depth"] >= depth_limit
            and row["be_byte_share"] >= policy.starvation_min_be_byte_share
        ):
            key = (
                *scope,
                "qos_starvation_queue_depth",
                float(depth_limit),
                policy.starvation_consecutive_windows,
            )
            hits[key].append((row["window_start_us"], float(row["max_queue_depth"])))
    for row in path_rows:
        limit = policy.classes[row["dscp_class"]].max_e2e_p999_ms
        if row["e2e_p999_ms"] > limit:
            key = (
                row["path_id"],
                None,
                row["dscp_class"],
                "e2e_p999_ms",
                float(limit),
                policy.consecutive_windows,
            )
            hits[key].append((row["window_start_us"], float(row["e2e_p999_ms"])))

    records: list[BreachRecord] = []
    starvation_windows: set[tuple[str, int | None, str, int]] = set()
    ordered = sorted(hits, key=lambda k: (k[0], k[1] or 0, k[2], k[3]))
    for key in ordered:
        path_id, hop_seq, dscp, metric, limit, required = key
        for run in find_runs(hits[key], policy.window_seconds * 1_000_000):
            sustained = len(run) >= required
            if sustained and metric == "qos_starvation_queue_depth":
                starvation_windows.update((path_id, hop_seq, dscp, start) for start, _ in run)
            records.append(
                BreachRecord(
                    path_id=path_id,
                    hop_seq=hop_seq,
                    dscp_class=dscp,  # type: ignore[arg-type]
                    metric=metric,
                    threshold=limit,
                    peak_observed=max(value for _, value in run),
                    first_window_start=_iso(run[0][0]),
                    last_window_start=_iso(run[-1][0]),
                    window_count=len(run),
                    sustained=sustained,
                )
            )
    return records, len(starvation_windows)


def evidence_query(scenario_id: str, policy: SlaPolicy) -> str:
    """Self-contained SQL that reproduces the worst-windows table."""
    cases = " ".join(
        f"WHEN '{name}' THEN {policy.classes[name].max_hop_p999_excess_ms}"
        for name in sorted(policy.classes)
    )
    return (
        "SELECT path_id, hop_seq, dscp_class,\n"
        "       strftime(make_timestamp(window_start_us), '%Y-%m-%dT%H:%M:%SZ') AS window_start,\n"
        "       delivered, p50_ms, p95_ms, p99_ms, p999_ms, p999_excess_ms,\n"
        "       ipdv_p99_abs_ms, reorder_rate, loss_ratio, tail_loss_ratio, max_queue_depth,\n"
        f"       round(p999_excess_ms / (CASE dscp_class {cases} END), 3) AS budget_used\n"
        "FROM window_metrics\n"
        f"WHERE scenario_id = '{scenario_id}'\n"
        "ORDER BY budget_used DESC NULLS LAST, loss_ratio DESC,\n"
        "         path_id, hop_seq, dscp_class, window_start\n"
        f"LIMIT {WORST_LIMIT}"
    )


def _coverage_gaps(hop_rows: list[dict[str, Any]], hop_counts: dict[str, int],
                   policy: SlaPolicy) -> list[str]:
    seen = {(r["path_id"], r["hop_seq"], r["dscp_class"]) for r in hop_rows}
    return [
        f"{path} hop {hop} {dscp}"
        for path, count in sorted(hop_counts.items())
        for hop in range(1, count + 1)
        for dscp in sorted(policy.classes)
        if (path, hop, dscp) not in seen
    ]


def evaluate(
    con: duckdb.DuckDBPyConnection, scenario_id: str, policy: SlaPolicy
) -> AcceptanceReport:
    """Derive a verdict purely from window metrics, quarantine and policy."""
    where = "WHERE scenario_id = ? ORDER BY "
    hop_rows = _rows(
        con,
        f"SELECT * FROM window_metrics {where} path_id, hop_seq, dscp_class, window_start_us",
        [scenario_id],
    )
    path_rows = _rows(
        con,
        f"SELECT * FROM path_window_metrics {where} path_id, dscp_class, window_start_us",
        [scenario_id],
    )
    quarantine = {
        r["reason_code"]: r["n"]
        for r in _rows(
            con,
            "SELECT reason_code, count(*) AS n FROM quarantine_events "
            "WHERE scenario_id = ? GROUP BY reason_code ORDER BY reason_code",
            [scenario_id],
        )
    }
    accepted = _rows(
        con, "SELECT count(*) AS n FROM telemetry_events WHERE scenario_id = ?", [scenario_id]
    )[0]["n"]
    hop_counts = {
        r["path_id"]: r["n"]
        for r in _rows(
            con,
            "SELECT path_id, max(hop_count) AS n FROM telemetry_events "
            "WHERE scenario_id = ? GROUP BY path_id",
            [scenario_id],
        )
    }

    records, starvation_windows = _detect(hop_rows, path_rows, policy)
    breaches = [r for r in records if r.sustained]
    transients = [r for r in records if not r.sustained]
    quarantined = sum(quarantine.values())
    ratio = quarantined / (accepted + quarantined) if accepted + quarantined else 0.0

    failures: list[str] = []
    warnings: list[str] = []
    if not hop_rows:
        failures.append("no accepted telemetry: nothing to certify")
    gaps = _coverage_gaps(hop_rows, hop_counts, policy)
    if gaps:
        failures.append(f"missing evidence for {len(gaps)} stream(s), first: {gaps[0]}")
    if ratio > policy.max_quarantine_ratio:
        failures.append(
            f"quarantine ratio {ratio:.4f} exceeds {policy.max_quarantine_ratio}"
        )
    if breaches:
        failures.append(f"{len(breaches)} sustained SLA breach(es)")
    if starvation_windows:
        failures.append(f"QoS starvation in {starvation_windows} window(s)")

    if quarantined:
        detail = ", ".join(f"{k}={v}" for k, v in quarantine.items())
        warnings.append(f"{quarantined} event(s) quarantined ({detail})")
    thin = sum(1 for r in hop_rows if r["delivered"] < policy.min_samples_per_window)
    if thin:
        warnings.append(
            f"{thin} window(s) have fewer than {policy.min_samples_per_window} samples; "
            "their p99.9 is weak evidence"
        )

    if failures:
        verdict, reasons = Verdict.FAIL, failures
    elif warnings:
        verdict, reasons = Verdict.CONDITIONAL_PASS, warnings
    else:
        note = "no sustained breach"
        if transients:
            note += f"; {len(transients)} transient(s) debounced"
        verdict, reasons = Verdict.PASS, [note]

    budget_rows = _rows(
        con,
        "SELECT path_id, hop_seq, dscp_class, "
        "round(avg(mean_propagation_ms), 4) AS propagation_ms, "
        "round(avg(mean_serialization_ms), 6) AS serialization_ms, "
        "round(avg(mean_switching_ms), 4) AS switching_ms, "
        "round(avg(mean_queueing_ms), 4) AS queueing_ms, "
        "max(p999_ms) AS worst_p999_ms "
        "FROM window_metrics WHERE scenario_id = ? "
        "GROUP BY ALL ORDER BY path_id, hop_seq, dscp_class",
        [scenario_id],
    )
    report = AcceptanceReport(
        scenario_id=scenario_id,
        verdict=verdict,
        verdict_reasons=reasons,
        policy_version=policy.policy_version,
        policy_sha256=policy_digest(policy),
        evidence_sha256=sha256_json(
            {"hops": hop_rows, "paths": path_rows, "quarantine": quarantine}
        ),
        window_seconds=policy.window_seconds,
        consecutive_windows=policy.consecutive_windows,
        accepted_events=accepted,
        quarantined_events=quarantined,
        quarantine_by_reason=quarantine,
        evaluated_windows=len(hop_rows),
        qos_starvation_windows=starvation_windows,
        breaches=breaches,
        transients=transients,
        warnings=warnings,
        worst_windows=_rows(con, evidence_query(scenario_id, policy), []),
        delay_budget=budget_rows,
    )
    report.report_sha256 = report.compute_digest()
    return report


def _table(headers: list[str], rows: list[list[Any]]) -> list[str]:
    if not rows:
        return ["_None._"]
    lines = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    lines += ["| " + " | ".join("-" if c is None else str(c) for c in r) + " |" for r in rows]
    return lines


def _breach_rows(records: list[BreachRecord]) -> list[list[Any]]:
    return [
        [
            b.path_id,
            "e2e" if b.hop_seq is None else b.hop_seq,
            b.dscp_class,
            b.metric,
            b.threshold,
            b.peak_observed,
            b.window_count,
            b.first_window_start,
        ]
        for b in records
    ]


def render_handover(report: AcceptanceReport, policy: SlaPolicy) -> str:
    breach_headers = ["Path", "Hop", "Class", "Metric", "Limit", "Peak", "Windows", "From (UTC)"]
    worst_keys = [
        "path_id", "hop_seq", "dscp_class", "window_start", "p99_ms", "p999_ms",
        "p999_excess_ms", "ipdv_p99_abs_ms", "loss_ratio", "max_queue_depth", "budget_used",
    ]
    budget_keys = [
        "path_id", "hop_seq", "dscp_class", "propagation_ms", "serialization_ms",
        "switching_ms", "queueing_ms", "worst_p999_ms",
    ]
    lines = [
        f"# NOC Handover Pack: `{report.scenario_id}`",
        "",
        f"## Verdict: {report.verdict.value}",
        "",
        *[f"- {reason}" for reason in report.verdict_reasons],
        "",
        f"- Policy version: `{report.policy_version}`",
        f"- Policy SHA-256: `{report.policy_sha256}`",
        f"- Evidence SHA-256: `{report.evidence_sha256}`",
        f"- Report SHA-256: `{report.report_sha256}`",
        f"- Events accepted / quarantined: {report.accepted_events} / {report.quarantined_events}",
        f"- Windows evaluated: {report.evaluated_windows} "
        f"({report.window_seconds} s, breach needs {report.consecutive_windows} adjacent)",
        f"- QoS starvation windows: {report.qos_starvation_windows}",
        "",
        "## Warnings",
        "",
        *([f"- {w}" for w in report.warnings] or ["_None._"]),
        "",
        "## Sustained breaches",
        "",
        *_table(breach_headers, _breach_rows(report.breaches)),
        "",
        "## Debounced transients (not counted)",
        "",
        *_table(breach_headers, _breach_rows(report.transients)),
        "",
        "## Worst offending windows",
        "",
        "`budget_used` is p99.9 excess over propagation divided by the class limit.",
        "",
        *_table(worst_keys, [[w[k] for k in worst_keys] for w in report.worst_windows]),
        "",
        "## Delay budget (mean of window means, ms)",
        "",
        *_table(budget_keys, [[r[k] for k in budget_keys] for r in report.delay_budget]),
        "",
        "## Evidence query (DuckDB)",
        "",
        f"Rebuild the database with `run-scenario {report.scenario_id} --db audit.duckdb`, then run:",
        "",
        "```sql",
        evidence_query(report.scenario_id, policy),
        "```",
        "",
        "## Sign-off",
        "",
        "| Role | Name | Date | Signature |",
        "|---|---|---|---|",
        "| NOC shift lead | | | |",
        "| Backbone engineering | | | |",
        "",
    ]
    return "\n".join(lines)


def write_artifacts(report: AcceptanceReport, policy: SlaPolicy, reports_dir: Path) -> Path:
    target = reports_dir / report.scenario_id
    target.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(report.model_dump(mode="json"), indent=2, sort_keys=True) + "\n"
    (target / "acceptance_report.json").write_text(payload, encoding="utf-8", newline="\n")
    (target / "handover_pack.md").write_text(
        render_handover(report, policy), encoding="utf-8", newline="\n"
    )
    return target
