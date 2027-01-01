# packet-sla-audit

Packet latency, jitter budget and handover audit engine. DuckDB does the work
offline or in CI; a small FastAPI service serves the committed results.

All telemetry, topology, distances and thresholds here are **synthetic and
illustrative**. Replace them with contracted values before signing off a circuit.

## How a verdict is reached

| Verdict | Condition |
|---|---|
| FAIL | Any sustained breach, QoS starvation, quarantine ratio above the limit, missing hop/class, or no data |
| CONDITIONAL_PASS | No failure, but rows were quarantined or some windows have too few samples |
| PASS | Neither of the above; short transients are listed but do not count |

- Windows are 30 s and non-overlapping, so one spike cannot count several times.
- Latency is checked per hop (p99.9 minus propagation) and end to end.
- IPDV follows RFC 3393 over consecutive sequence numbers; the SLA uses p99 of the absolute value.
- Reordering follows the RFC 4737 sequence rule.
- `tail_loss_ratio` means the share of offered packets lost to egress tail drop.
- Starvation: EF/AF41 queue depth at or above its limit while BE holds at least 75% of hop bytes,
  for 2 adjacent windows.

## 1. Install, test, generate, benchmark

Needs Python 3.13.

```bash
python3.13 -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements-ingest.txt
pip install -e .
pytest
packet-sla-audit run-all
packet-sla-audit diff-baselines clean_handover ef_starvation
python benchmarks/bench_cpu.py       # Linux/macOS only (uses the resource module)
```

Expected: `PASS`, `FAIL`, `CONDITIONAL_PASS`, `PASS` for `clean_handover`,
`ef_starvation`, `clock_skew_flap`, `borderline_hysteresis`.

Your own telemetry (CSV or JSONL, fields as in `TelemetryEvent`, with
`scenario_id` matching the name you give):

```bash
packet-sla-audit run-scenario my_circuit --input telemetry.jsonl --db audit.duckdb
```

Commit a `reports/my_circuit/` folder only if that data may be public.

## 2. Check the web service in a clean environment

```bash
deactivate
python3.13 -m venv .venv-web
source .venv-web/bin/activate
pip install -r requirements-web.txt
python scripts/check_web_runtime.py
export PORT=10000
uvicorn packet_sla_audit.api:app --app-dir src --host 0.0.0.0 --port 10000
```

In a second terminal:

```bash
curl -i http://127.0.0.1:10000/health
curl -s http://127.0.0.1:10000/ | head -20
curl -s http://127.0.0.1:10000/scenarios
curl -s http://127.0.0.1:10000/reports/ef_starvation | head -c 600
```

## 3. Push to GitHub

Create an empty repository named `packet-sla-audit` on GitHub (no README), then:

```bash
git init -b main
git add .
git commit -m "Packet SLA audit engine with acceptance reports"
GITHUB_USER="your-github-username"
git remote add origin "https://github.com/$GITHUB_USER/packet-sla-audit.git"
git push -u origin main
```

Wait for both CI jobs to turn green. CI regenerates the reports and fails if
they differ from the committed ones.

## 4. Deploy on Render

**Blueprint (recommended)**

1. Render Dashboard, **New -> Blueprint**.
2. Connect GitHub and pick `packet-sla-audit`. Render reads `render.yaml`.
3. Confirm the plan shows **Free**, then apply.

**Or New -> Web Service** (manual; `render.yaml` is not applied)

| Setting | Value |
|---|---|
| Language | Python 3 |
| Branch | `main` |
| Region | Singapore (closest listed region to Mumbai) |
| Build command | `pip install -r requirements-web.txt` |
| Start command | `uvicorn packet_sla_audit.api:app --app-dir src --host 0.0.0.0 --port $PORT` |
| Instance type | Free |
| Health check path | `/health` |

**Verify that digests survive a redeploy** (use your service URL):

```bash
URL="https://packet-sla-audit.onrender.com"
curl -fsS "$URL/health"
curl -fsS "$URL/scenarios" > before.json
# Dashboard: Manual Deploy -> Deploy latest commit. Wait until it shows Live.
curl -fsS "$URL/scenarios" > after.json
diff before.json after.json && echo "digests identical"
rm before.json after.json
```

A free service spins down after 15 minutes without traffic and takes about a
minute to wake, so open the URL before you demo it.

## Optional external Postgres

The committed files always take priority. To add summaries held in an external
database, uncomment `psycopg` in `requirements-web.txt`, set `DATABASE_URL` in
the Render Dashboard (use a read-only role), and load rows with:

```bash
packet-sla-audit export-report ef_starvation --format postgres-sql | psql "$ADMIN_DATABASE_URL"
```
