"""Command line entry point for local and CI runs."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from packet_sla_audit.contracts import ID_PATTERN, AcceptanceReport, canonical_json, diff_reports

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_REPORTS = ROOT / "reports"
DEFAULT_POLICY = ROOT / "scenarios" / "sla_profiles.yaml"


def _scenario_id(value: str) -> str:
    if not re.fullmatch(ID_PATTERN, value):
        raise argparse.ArgumentTypeError("use 1-64 characters from a-z, 0-9 and _")
    return value


def run_scenario(
    scenario_id: str,
    policy_path: Path = DEFAULT_POLICY,
    reports_dir: Path = DEFAULT_REPORTS,
    database: str = ":memory:",
    input_file: Path | None = None,
) -> AcceptanceReport:
    # Imported here so that diff/export work without DuckDB or PyYAML.
    from packet_sla_audit import acceptance, budget, generator, ingest

    policy = acceptance.load_policy(policy_path)
    con = ingest.connect(database)
    try:
        if input_file is None:
            records = ingest.records_from_rows(generator.generate(scenario_id))
            source = "generator"
        else:
            records = ingest.records_from_file(input_file)
            source = input_file.name
        ingest.load(con, scenario_id, records, source)
        budget.compute_windows(con, scenario_id, policy.window_seconds)
        report = acceptance.evaluate(con, scenario_id, policy)
        acceptance.write_artifacts(report, policy, reports_dir)
    finally:
        con.close()
    return report


def _read_report(reports_dir: Path, scenario_id: str) -> AcceptanceReport:
    path = reports_dir / scenario_id / "acceptance_report.json"
    return AcceptanceReport.model_validate_json(path.read_text(encoding="utf-8"))


def _postgres_upsert(report: AcceptanceReport) -> str:
    """SQL for `psql`, so the optional external database needs no extra tooling."""

    def quote(text: str) -> str:
        return "'" + text.replace("'", "''") + "'"

    body = canonical_json(report.model_dump(mode="json"))
    return (
        "CREATE TABLE IF NOT EXISTS sla_report_summaries (\n"
        "    scenario_id TEXT PRIMARY KEY,\n"
        "    report_json TEXT NOT NULL\n"
        ");\n"
        "INSERT INTO sla_report_summaries (scenario_id, report_json)\n"
        f"VALUES ({quote(report.scenario_id)}, {quote(body)})\n"
        "ON CONFLICT (scenario_id) DO UPDATE SET report_json = EXCLUDED.report_json;\n"
    )


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="packet-sla-audit")
    sub = parser.add_subparsers(dest="command", required=True)

    for name in ("run-scenario", "run-all"):
        cmd = sub.add_parser(name)
        cmd.add_argument("--policy", type=Path, default=DEFAULT_POLICY)
        cmd.add_argument("--reports-dir", type=Path, default=DEFAULT_REPORTS)
        cmd.add_argument("--db", default=":memory:", help="optional DuckDB file to keep")
        if name == "run-scenario":
            cmd.add_argument("scenario_id", type=_scenario_id)
            cmd.add_argument("--input", type=Path, help="CSV or JSONL telemetry instead")

    diff = sub.add_parser("diff-baselines")
    diff.add_argument("base", type=_scenario_id)
    diff.add_argument("target", type=_scenario_id)
    diff.add_argument("--reports-dir", type=Path, default=DEFAULT_REPORTS)

    export = sub.add_parser("export-report")
    export.add_argument("scenario_id", type=_scenario_id)
    export.add_argument("--format", choices=("json", "md", "postgres-sql"), default="json")
    export.add_argument("--out", type=Path, help="write here instead of stdout")
    export.add_argument("--reports-dir", type=Path, default=DEFAULT_REPORTS)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.command in ("run-scenario", "run-all"):
            if args.command == "run-all":
                from packet_sla_audit.generator import SCENARIOS

                targets, input_file = list(SCENARIOS), None
            else:
                targets, input_file = [args.scenario_id], args.input
            for scenario_id in targets:
                report = run_scenario(
                    scenario_id, args.policy, args.reports_dir, args.db, input_file
                )
                print(
                    f"{scenario_id:24} {report.verdict.value:17} "
                    f"breaches={len(report.breaches):<3} transients={len(report.transients):<3} "
                    f"quarantined={report.quarantined_events:<4} {report.report_sha256[:12]}"
                )
        elif args.command == "diff-baselines":
            result = diff_reports(
                _read_report(args.reports_dir, args.base),
                _read_report(args.reports_dir, args.target),
            )
            print(json.dumps(result, indent=2))
        else:
            report = _read_report(args.reports_dir, args.scenario_id)
            if args.format == "md":
                path = args.reports_dir / args.scenario_id / "handover_pack.md"
                text = path.read_text(encoding="utf-8")
            elif args.format == "json":
                text = json.dumps(report.model_dump(mode="json"), indent=2) + "\n"
            else:
                text = _postgres_upsert(report)
            if args.out:
                args.out.write_text(text, encoding="utf-8")
            else:
                sys.stdout.write(text)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
