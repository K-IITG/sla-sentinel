# NOC Handover Pack: `borderline_hysteresis`

## Verdict: PASS

- no sustained breach; 6 transient(s) debounced

- Policy version: `2027.1`
- Policy SHA-256: `e99607d290b4755c7bc902dbff221c2f0f62c254366b27ecee6b883335af63c5`
- Evidence SHA-256: `0798fe8c334bc4110baae27c6d319d1954711bd377deb2e3023c3623c3f6d527`
- Report SHA-256: `4936bb395760e53ff932a823c23fe70fd9879e0e3510ca80bd279ad20d4aac5f`
- Events accepted / quarantined: 259196 / 0
- Windows evaluated: 216 (30 s, breach needs 3 adjacent)
- QoS starvation windows: 0

## Warnings

_None._

## Sustained breaches

_None._

## Debounced transients (not counted)

| Path | Hop | Class | Metric | Limit | Peak | Windows | From (UTC) |
|---|---|---|---|---|---|---|---|
| POP-BOM-LON-01 | 2 | EF | ipdv_p99_abs_ms | 1.0 | 7.1704 | 1 | 2026-01-01T00:01:00Z |
| POP-BOM-LON-01 | 2 | EF | ipdv_p99_abs_ms | 1.0 | 7.0938 | 2 | 2026-01-01T00:02:30Z |
| POP-BOM-LON-01 | 2 | EF | ipdv_p99_abs_ms | 1.0 | 6.856 | 1 | 2026-01-01T00:04:30Z |
| POP-BOM-LON-01 | 2 | EF | p999_excess_ms | 3.0 | 7.5987 | 1 | 2026-01-01T00:01:00Z |
| POP-BOM-LON-01 | 2 | EF | p999_excess_ms | 3.0 | 7.8527 | 2 | 2026-01-01T00:02:30Z |
| POP-BOM-LON-01 | 2 | EF | p999_excess_ms | 3.0 | 7.5547 | 1 | 2026-01-01T00:04:30Z |

## Worst offending windows

`budget_used` is p99.9 excess over propagation divided by the class limit.

| path_id | hop_seq | dscp_class | window_start | p99_ms | p999_ms | p999_excess_ms | ipdv_p99_abs_ms | loss_ratio | max_queue_depth | budget_used |
|---|---|---|---|---|---|---|---|---|---|---|
| POP-BOM-LON-01 | 2 | EF | 2026-01-01T00:02:30Z | 4.055 | 11.6725 | 7.8527 | 6.3488 | 0.0 | 81 | 2.618 |
| POP-BOM-LON-01 | 2 | EF | 2026-01-01T00:03:00Z | 10.2801 | 11.4695 | 7.6497 | 7.0938 | 0.0 | 85 | 2.55 |
| POP-BOM-LON-01 | 2 | EF | 2026-01-01T00:01:00Z | 4.0867 | 11.4185 | 7.5987 | 7.1704 | 0.0 | 90 | 2.533 |
| POP-BOM-LON-01 | 2 | EF | 2026-01-01T00:04:30Z | 9.931 | 11.3745 | 7.5547 | 6.856 | 0.0 | 87 | 2.518 |
| POP-BOM-LON-01 | 2 | AF41 | 2026-01-01T00:00:00Z | 5.0883 | 5.966 | 2.1462 | 1.309 | 0.0 | 12 | 0.268 |
| POP-BOM-FRA-02 | 3 | AF41 | 2026-01-01T00:03:30Z | 3.2843 | 4.1855 | 2.1287 | 1.1894 | 0.0 | 12 | 0.266 |
| POP-BOM-LON-01 | 3 | AF41 | 2026-01-01T00:03:30Z | 3.3345 | 4.3816 | 2.1289 | 1.2503 | 0.0 | 12 | 0.266 |
| POP-BOM-LON-01 | 1 | BE | 2026-01-01T00:04:30Z | 41.2016 | 46.8844 | 10.1557 | 4.9085 | 0.0 | 12 | 0.254 |
| POP-BOM-LON-01 | 2 | AF41 | 2026-01-01T00:05:30Z | 5.1204 | 5.8005 | 1.9807 | 1.2733 | 0.0 | 12 | 0.248 |
| POP-BOM-FRA-02 | 2 | AF41 | 2026-01-01T00:03:00Z | 4.6774 | 5.3967 | 1.9687 | 1.3129 | 0.0 | 12 | 0.246 |

## Delay budget (mean of window means, ms)

| path_id | hop_seq | dscp_class | propagation_ms | serialization_ms | switching_ms | queueing_ms | worst_p999_ms |
|---|---|---|---|---|---|---|---|
| POP-BOM-FRA-02 | 1 | AF41 | 36.7287 | 6.4e-05 | 0.014 | 0.2497 | 38.5338 |
| POP-BOM-FRA-02 | 1 | BE | 36.7287 | 0.000112 | 0.0141 | 1.0103 | 45.337 |
| POP-BOM-FRA-02 | 1 | EF | 36.7287 | 1.6e-05 | 0.014 | 0.0399 | 37.1325 |
| POP-BOM-FRA-02 | 2 | AF41 | 3.428 | 6.4e-05 | 0.0141 | 0.2555 | 5.3967 |
| POP-BOM-FRA-02 | 2 | BE | 3.428 | 0.000112 | 0.014 | 0.9997 | 10.9302 |
| POP-BOM-FRA-02 | 2 | EF | 3.428 | 1.6e-05 | 0.014 | 0.0404 | 3.7658 |
| POP-BOM-FRA-02 | 3 | AF41 | 2.0568 | 0.00064 | 0.014 | 0.2506 | 4.1855 |
| POP-BOM-FRA-02 | 3 | BE | 2.0568 | 0.00112 | 0.0139 | 0.9876 | 9.6136 |
| POP-BOM-FRA-02 | 3 | EF | 2.0568 | 0.00016 | 0.014 | 0.0396 | 2.4045 |
| POP-BOM-LON-01 | 1 | AF41 | 36.7287 | 6.4e-05 | 0.0139 | 0.2505 | 38.6784 |
| POP-BOM-LON-01 | 1 | BE | 36.7287 | 0.000112 | 0.0141 | 1.0022 | 46.8844 |
| POP-BOM-LON-01 | 1 | EF | 36.7287 | 1.6e-05 | 0.014 | 0.0398 | 37.1537 |
| POP-BOM-LON-01 | 2 | AF41 | 3.8198 | 6.4e-05 | 0.014 | 0.2518 | 5.966 |
| POP-BOM-LON-01 | 2 | BE | 3.8198 | 0.000112 | 0.0141 | 1.0116 | 11.1274 |
| POP-BOM-LON-01 | 2 | EF | 3.8198 | 1.6e-05 | 0.014 | 0.0621 | 11.6725 |
| POP-BOM-LON-01 | 3 | AF41 | 2.2527 | 0.00064 | 0.014 | 0.2464 | 4.3816 |
| POP-BOM-LON-01 | 3 | BE | 2.2527 | 0.00112 | 0.014 | 1.0003 | 9.4867 |
| POP-BOM-LON-01 | 3 | EF | 2.2527 | 0.00016 | 0.014 | 0.04 | 2.5733 |

## Evidence query (DuckDB)

Rebuild the database with `run-scenario borderline_hysteresis --db audit.duckdb`, then run:

```sql
SELECT path_id, hop_seq, dscp_class,
       strftime(make_timestamp(window_start_us), '%Y-%m-%dT%H:%M:%SZ') AS window_start,
       delivered, p50_ms, p95_ms, p99_ms, p999_ms, p999_excess_ms,
       ipdv_p99_abs_ms, reorder_rate, loss_ratio, tail_loss_ratio, max_queue_depth,
       round(p999_excess_ms / (CASE dscp_class WHEN 'AF41' THEN 8.0 WHEN 'BE' THEN 40.0 WHEN 'EF' THEN 3.0 END), 3) AS budget_used
FROM window_metrics
WHERE scenario_id = 'borderline_hysteresis'
ORDER BY budget_used DESC NULLS LAST, loss_ratio DESC,
         path_id, hop_seq, dscp_class, window_start
LIMIT 10
```

## Sign-off

| Role | Name | Date | Signature |
|---|---|---|---|
| NOC shift lead | | | |
| Backbone engineering | | | |
