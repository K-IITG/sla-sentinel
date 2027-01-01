# NOC Handover Pack: `ef_starvation`

## Verdict: FAIL

- 12 sustained SLA breach(es)
- QoS starvation in 8 window(s)

- Policy version: `2027.1`
- Policy SHA-256: `e99607d290b4755c7bc902dbff221c2f0f62c254366b27ecee6b883335af63c5`
- Evidence SHA-256: `58528b0534245df6a73161738038d7efc8dce8af8c7ba0707574f28bb20871ea`
- Report SHA-256: `e6b37a7769488596e7400789c80843103093fd2a0d4d646947295cf001bb25a0`
- Events accepted / quarantined: 258540 / 0
- Windows evaluated: 216 (30 s, breach needs 3 adjacent)
- QoS starvation windows: 8

## Warnings

_None._

## Sustained breaches

| Path | Hop | Class | Metric | Limit | Peak | Windows | From (UTC) |
|---|---|---|---|---|---|---|---|
| POP-BOM-LON-01 | e2e | AF41 | e2e_p999_ms | 65.0 | 74.2297 | 4 | 2026-01-01T00:02:00Z |
| POP-BOM-LON-01 | e2e | EF | e2e_p999_ms | 55.0 | 72.9328 | 4 | 2026-01-01T00:02:00Z |
| POP-BOM-LON-01 | 1 | AF41 | ipdv_p99_abs_ms | 4.0 | 19.9921 | 4 | 2026-01-01T00:02:00Z |
| POP-BOM-LON-01 | 1 | AF41 | loss_ratio | 0.005 | 0.035 | 4 | 2026-01-01T00:02:00Z |
| POP-BOM-LON-01 | 1 | AF41 | p999_excess_ms | 8.0 | 30.0022 | 4 | 2026-01-01T00:02:00Z |
| POP-BOM-LON-01 | 1 | AF41 | qos_starvation_queue_depth | 400.0 | 900.0 | 4 | 2026-01-01T00:02:00Z |
| POP-BOM-LON-01 | 1 | AF41 | tail_loss_ratio | 0.002 | 0.035 | 4 | 2026-01-01T00:02:00Z |
| POP-BOM-LON-01 | 1 | EF | ipdv_p99_abs_ms | 1.0 | 19.8977 | 4 | 2026-01-01T00:02:00Z |
| POP-BOM-LON-01 | 1 | EF | loss_ratio | 0.001 | 0.033333 | 4 | 2026-01-01T00:02:00Z |
| POP-BOM-LON-01 | 1 | EF | p999_excess_ms | 3.0 | 29.9938 | 4 | 2026-01-01T00:02:00Z |
| POP-BOM-LON-01 | 1 | EF | qos_starvation_queue_depth | 300.0 | 900.0 | 4 | 2026-01-01T00:02:00Z |
| POP-BOM-LON-01 | 1 | EF | tail_loss_ratio | 0.0005 | 0.033333 | 4 | 2026-01-01T00:02:00Z |

## Debounced transients (not counted)

_None._

## Worst offending windows

`budget_used` is p99.9 excess over propagation divided by the class limit.

| path_id | hop_seq | dscp_class | window_start | p99_ms | p999_ms | p999_excess_ms | ipdv_p99_abs_ms | loss_ratio | max_queue_depth | budget_used |
|---|---|---|---|---|---|---|---|---|---|---|
| POP-BOM-LON-01 | 1 | EF | 2026-01-01T00:02:30Z | 66.5768 | 66.722 | 29.9933 | 18.7692 | 0.0325 | 900 | 9.998 |
| POP-BOM-LON-01 | 1 | EF | 2026-01-01T00:03:30Z | 66.5002 | 66.7225 | 29.9938 | 19.0901 | 0.024167 | 900 | 9.998 |
| POP-BOM-LON-01 | 1 | EF | 2026-01-01T00:03:00Z | 66.4824 | 66.7169 | 29.9882 | 19.0719 | 0.033333 | 900 | 9.996 |
| POP-BOM-LON-01 | 1 | EF | 2026-01-01T00:02:00Z | 66.4837 | 66.6974 | 29.9687 | 19.8977 | 0.0325 | 900 | 9.99 |
| POP-BOM-LON-01 | 1 | AF41 | 2026-01-01T00:02:30Z | 66.5776 | 66.7309 | 30.0022 | 19.9921 | 0.026667 | 900 | 3.75 |
| POP-BOM-LON-01 | 1 | AF41 | 2026-01-01T00:02:00Z | 66.507 | 66.6874 | 29.9587 | 19.4296 | 0.035 | 900 | 3.745 |
| POP-BOM-LON-01 | 1 | AF41 | 2026-01-01T00:03:30Z | 66.5031 | 66.6827 | 29.954 | 19.8248 | 0.021667 | 900 | 3.744 |
| POP-BOM-LON-01 | 1 | AF41 | 2026-01-01T00:03:00Z | 66.3928 | 66.6289 | 29.9002 | 18.8783 | 0.029167 | 899 | 3.738 |
| POP-BOM-FRA-02 | 2 | AF41 | 2026-01-01T00:03:30Z | 4.5396 | 5.6865 | 2.2585 | 1.0864 | 0.0 | 12 | 0.282 |
| POP-BOM-FRA-02 | 3 | AF41 | 2026-01-01T00:00:00Z | 3.2486 | 4.3072 | 2.2504 | 1.2154 | 0.0 | 12 | 0.281 |

## Delay budget (mean of window means, ms)

| path_id | hop_seq | dscp_class | propagation_ms | serialization_ms | switching_ms | queueing_ms | worst_p999_ms |
|---|---|---|---|---|---|---|---|
| POP-BOM-FRA-02 | 1 | AF41 | 36.7287 | 6.4e-05 | 0.014 | 0.2514 | 38.6829 |
| POP-BOM-FRA-02 | 1 | BE | 36.7287 | 0.000112 | 0.014 | 1.0165 | 45.1843 |
| POP-BOM-FRA-02 | 1 | EF | 36.7287 | 1.6e-05 | 0.014 | 0.0406 | 37.0774 |
| POP-BOM-FRA-02 | 2 | AF41 | 3.428 | 6.4e-05 | 0.014 | 0.2498 | 5.6865 |
| POP-BOM-FRA-02 | 2 | BE | 3.428 | 0.000112 | 0.014 | 1.0047 | 12.6855 |
| POP-BOM-FRA-02 | 2 | EF | 3.428 | 1.6e-05 | 0.014 | 0.04 | 3.7319 |
| POP-BOM-FRA-02 | 3 | AF41 | 2.0568 | 0.00064 | 0.014 | 0.2518 | 4.3072 |
| POP-BOM-FRA-02 | 3 | BE | 2.0568 | 0.00112 | 0.014 | 0.9892 | 9.6826 |
| POP-BOM-FRA-02 | 3 | EF | 2.0568 | 0.00016 | 0.014 | 0.0393 | 2.4189 |
| POP-BOM-LON-01 | 1 | AF41 | 36.7287 | 6.4e-05 | 0.014 | 6.5628 | 66.7309 |
| POP-BOM-LON-01 | 1 | BE | 36.7287 | 0.000315 | 0.014 | 1.8428 | 43.8108 |
| POP-BOM-LON-01 | 1 | EF | 36.7287 | 1.6e-05 | 0.014 | 6.3698 | 66.7225 |
| POP-BOM-LON-01 | 2 | AF41 | 3.8198 | 6.4e-05 | 0.014 | 0.2493 | 5.9446 |
| POP-BOM-LON-01 | 2 | BE | 3.8198 | 0.000112 | 0.014 | 0.9945 | 13.9519 |
| POP-BOM-LON-01 | 2 | EF | 3.8198 | 1.6e-05 | 0.014 | 0.0392 | 4.1551 |
| POP-BOM-LON-01 | 3 | AF41 | 2.2527 | 0.00064 | 0.0141 | 0.2538 | 4.3763 |
| POP-BOM-LON-01 | 3 | BE | 2.2527 | 0.00112 | 0.0141 | 0.9914 | 9.6947 |
| POP-BOM-LON-01 | 3 | EF | 2.2527 | 0.00016 | 0.014 | 0.0393 | 2.5574 |

## Evidence query (DuckDB)

Rebuild the database with `run-scenario ef_starvation --db audit.duckdb`, then run:

```sql
SELECT path_id, hop_seq, dscp_class,
       strftime(make_timestamp(window_start_us), '%Y-%m-%dT%H:%M:%SZ') AS window_start,
       delivered, p50_ms, p95_ms, p99_ms, p999_ms, p999_excess_ms,
       ipdv_p99_abs_ms, reorder_rate, loss_ratio, tail_loss_ratio, max_queue_depth,
       round(p999_excess_ms / (CASE dscp_class WHEN 'AF41' THEN 8.0 WHEN 'BE' THEN 40.0 WHEN 'EF' THEN 3.0 END), 3) AS budget_used
FROM window_metrics
WHERE scenario_id = 'ef_starvation'
ORDER BY budget_used DESC NULLS LAST, loss_ratio DESC,
         path_id, hop_seq, dscp_class, window_start
LIMIT 10
```

## Sign-off

| Role | Name | Date | Signature |
|---|---|---|---|
| NOC shift lead | | | |
| Backbone engineering | | | |
