"""Stateless read-only web service over committed acceptance artifacts.

Must not import duckdb, yaml or any other ingest dependency.
"""

from __future__ import annotations

import logging
import os
import re
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse, JSONResponse, Response
from jinja2 import Environment

from packet_sla_audit.contracts import ID_PATTERN, AcceptanceReport, diff_reports

log = logging.getLogger("packet_sla_audit")
REPORTS_DIR = Path(
    os.environ.get("PSA_REPORTS_DIR", Path(__file__).resolve().parents[2] / "reports")
).resolve()
ID_RE = re.compile(ID_PATTERN)

app = FastAPI(title="Packet SLA Audit", version="1.0.0")


def _artifact(scenario_id: str, filename: str) -> Path | None:
    """Resolve an artifact path, refusing anything outside REPORTS_DIR."""
    if not ID_RE.fullmatch(scenario_id):
        return None
    path = (REPORTS_DIR / scenario_id / filename).resolve()
    if not path.is_relative_to(REPORTS_DIR) or not path.is_file():
        return None
    return path


def _database_reports(scenario_id: str | None = None) -> list[AcceptanceReport]:
    """Optional read-only Postgres fallback; any failure degrades to files only."""
    url = os.environ.get("DATABASE_URL")
    if not url:
        return []
    try:
        import psycopg  # optional: see requirements-web.txt

        with psycopg.connect(url, connect_timeout=3) as con:
            con.read_only = True
            sql = "SELECT report_json FROM sla_report_summaries"
            if scenario_id is None:
                rows = con.execute(sql + " ORDER BY scenario_id LIMIT 100").fetchall()
            else:
                rows = con.execute(sql + " WHERE scenario_id = %s", (scenario_id,)).fetchall()
        return [AcceptanceReport.model_validate_json(row[0]) for row in rows]
    except Exception as exc:  # the dashboard must stay up without the database
        log.warning("DATABASE_URL lookup skipped: %s", type(exc).__name__)
        return []


def _load(scenario_id: str) -> AcceptanceReport | None:
    path = _artifact(scenario_id, "acceptance_report.json")
    if path is not None:
        try:
            return AcceptanceReport.model_validate_json(path.read_text(encoding="utf-8"))
        except ValueError:
            log.error("invalid report artifact for %s", scenario_id)
            raise HTTPException(500, "report artifact failed validation") from None
    if not ID_RE.fullmatch(scenario_id):
        return None
    found = _database_reports(scenario_id)
    return found[0] if found else None


def _require(scenario_id: str) -> AcceptanceReport:
    report = _load(scenario_id)
    if report is None:
        raise HTTPException(404, "scenario not found")
    return report


def _all_reports() -> list[tuple[AcceptanceReport, str]]:
    found: dict[str, tuple[AcceptanceReport, str]] = {}
    if REPORTS_DIR.is_dir():
        for child in sorted(REPORTS_DIR.iterdir()):
            if _artifact(child.name, "acceptance_report.json"):
                report = _load(child.name)
                if report:
                    found[child.name] = (report, "file")
    for report in _database_reports():
        found.setdefault(report.scenario_id, (report, "postgres"))
    return [found[key] for key in sorted(found)]


PAGE = Environment(autoescape=True).from_string(
    """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>NOC Handover Dashboard</title>
<style>
:root{--bg:#0d1117;--card:#161b22;--line:#30363d;--fg:#e6edf3;--dim:#8b949e}
*{box-sizing:border-box}
body{margin:0;padding:24px 16px;background:var(--bg);color:var(--fg);
     font:15px/1.5 system-ui,sans-serif}
main{max-width:1100px;margin:auto}
h1{font-size:22px;margin:0}h2{font-size:17px;margin:0;overflow-wrap:anywhere}
p.sub{color:var(--dim);margin:4px 0 20px}
.grid{display:grid;gap:14px;grid-template-columns:repeat(auto-fit,minmax(320px,1fr))}
.card{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:16px;
      min-width:0}
.badge{display:inline-block;padding:2px 10px;border-radius:99px;font-weight:700;
       font-size:12px;color:#0d1117;margin:8px 0}
.PASS{background:#3fb950}.CONDITIONAL_PASS{background:#d29922}.FAIL{background:#f85149}
dl{display:grid;grid-template-columns:auto 1fr;gap:2px 12px;margin:8px 0}
dt{color:var(--dim)}dd{margin:0;text-align:right}
code{font-size:12px;overflow-wrap:anywhere}
ul{padding-left:18px;margin:8px 0}
a{color:#58a6ff;margin-right:12px}
.scroll{overflow-x:auto}
table{border-collapse:collapse;width:100%;font-size:12px}
th,td{border-bottom:1px solid var(--line);padding:3px 6px;text-align:left;white-space:nowrap}
</style>
</head>
<body><main>
<h1>Packet SLA &amp; Handover Audit</h1>
<p class="sub">Precomputed acceptance artifacts from synthetic telemetry. Read-only.</p>
{% if not items %}<p>No reports found. Run <code>run-all</code> and commit reports/.</p>{% endif %}
<div class="grid">
{% for r, source in items %}
<section class="card">
  <h2>{{ r.scenario_id }}</h2>
  <span class="badge {{ r.verdict.value }}">{{ r.verdict.value }}</span>
  <ul>{% for reason in r.verdict_reasons %}<li>{{ reason }}</li>{% endfor %}</ul>
  <dl>
    <dt>Sustained breaches</dt><dd>{{ r.breaches|length }}</dd>
    <dt>Debounced transients</dt><dd>{{ r.transients|length }}</dd>
    <dt>QoS starvation windows</dt><dd>{{ r.qos_starvation_windows }}</dd>
    <dt>Quarantined events</dt><dd>{{ r.quarantined_events }}</dd>
    <dt>Accepted events</dt><dd>{{ r.accepted_events }}</dd>
  </dl>
  <div>Policy <code>{{ r.policy_sha256 }}</code></div>
  <div>Report <code>{{ r.report_sha256 }}</code></div>
  {% set starved = r.breaches|selectattr("metric","equalto","qos_starvation_queue_depth")|list %}
  {% if starved %}
  <div class="scroll"><table>
    <tr><th>Path</th><th>Hop</th><th>Class</th><th>Peak depth</th><th>Windows</th><th>From</th></tr>
    {% for b in starved %}<tr><td>{{ b.path_id }}</td><td>{{ b.hop_seq }}</td>
    <td>{{ b.dscp_class }}</td><td>{{ b.peak_observed|int }}</td><td>{{ b.window_count }}</td>
    <td>{{ b.first_window_start }}</td></tr>{% endfor %}
  </table></div>
  {% endif %}
  <p><a href="/reports/{{ r.scenario_id }}">JSON report</a>
  {% if source == "file" %}<a href="/reports/{{ r.scenario_id }}/handover">Handover pack</a>{% endif %}
  {% if r.scenario_id != "clean_handover" %}
  <a href="/diff?base=clean_handover&amp;target={{ r.scenario_id }}">Diff vs clean</a>{% endif %}
  </p>
</section>
{% endfor %}
</div>
</main></body></html>
"""
)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.head("/", include_in_schema=False)
def dashboard_head() -> Response:
    return Response(media_type="text/html")


@app.get("/", response_class=HTMLResponse)
def dashboard() -> HTMLResponse:
    return HTMLResponse(PAGE.render(items=_all_reports()))


@app.get("/scenarios")
def scenarios() -> JSONResponse:
    return JSONResponse(
        {
            "scenarios": [
                {
                    "scenario_id": r.scenario_id,
                    "verdict": r.verdict.value,
                    "sustained_breaches": len(r.breaches),
                    "quarantined_events": r.quarantined_events,
                    "qos_starvation_windows": r.qos_starvation_windows,
                    "policy_sha256": r.policy_sha256,
                    "report_sha256": r.report_sha256,
                    "source": source,
                }
                for r, source in _all_reports()
            ]
        }
    )


@app.get("/reports/{scenario_id}")
def report_json(scenario_id: str) -> JSONResponse:
    return JSONResponse(_require(scenario_id).model_dump(mode="json"))


@app.get("/reports/{scenario_id}/handover")
def handover(scenario_id: str) -> Response:
    path = _artifact(scenario_id, "handover_pack.md")
    if path is None:
        raise HTTPException(404, "handover pack not found")
    return Response(path.read_bytes(), media_type="text/markdown; charset=utf-8")


@app.get("/diff")
def diff(
    base: str = Query(..., max_length=64), target: str = Query(..., max_length=64)
) -> dict[str, Any]:
    return diff_reports(_require(base), _require(target))
