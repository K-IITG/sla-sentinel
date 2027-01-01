# NOC Handover Pack: `clock_skew_flap`

## Verdict: CONDITIONAL_PASS

- 622 event(s) quarantined (clock_skew=622)

- Policy version: `2027.1`
- Policy SHA-256: `e99607d290b4755c7bc902dbff221c2f0f62c254366b27ecee6b883335af63c5`
- Evidence SHA-256: `f6a2ad286e19316b7e26026621eae033c5c380b9f449adbd8ffb3bc7c987c1a9`
- Report SHA-256: `0d21911384c2c8e0fda52abbe6f66333f7d34e1cd942efc7712d59fc762b669b`
- Events accepted / quarantined: 258573 / 622
- Windows evaluated: 216 (30 s, breach needs 3 adjacent)
- QoS starvation windows: 0

## Warnings

- 622 event(s) quarantined (clock_skew=622)

## Sustained breaches

_None._

## Debounced transients (not counted)

_None._

## Worst offending windows

`budget_used` is p99.9 excess over propagation divided by the class limit.

| path_id | hop_seq | dscp_class | window_start | p99_ms | p999_ms | p999_excess_ms | ipdv_p99_abs_ms | loss_ratio | max_queue_depth | budget_used |
|---|---|---|---|---|---|---|---|---|---|---|
| POP-BOM-LON-01 | 1 | AF41 | 2026-01-01T00:01:00Z | 38.0124 | 38.9062 | 2.1775 | 1.4142 | 0.0 | 12 | 0.272 |
| POP-BOM-FRA-02 | 1 | AF41 | 2026-01-01T00:05:00Z | 38.0188 | 38.8527 | 2.124 | 1.3221 | 0.0 | 12 | 0.266 |
| POP-BOM-FRA-02 | 2 | AF41 | 2026-01-01T00:00:30Z | 4.6978 | 5.4471 | 2.0191 | 1.2543 | 0.0 | 12 | 0.252 |
| POP-BOM-FRA-02 | 2 | AF41 | 2026-01-01T00:02:00Z | 4.5964 | 5.4289 | 2.0009 | 1.2668 | 0.0 | 12 | 0.25 |
| POP-BOM-FRA-02 | 3 | AF41 | 2026-01-01T00:00:30Z | 3.3206 | 3.928 | 1.8712 | 1.3112 | 0.0 | 12 | 0.234 |
| POP-BOM-FRA-02 | 3 | AF41 | 2026-01-01T00:03:30Z | 3.2523 | 3.9242 | 1.8674 | 1.244 | 0.0 | 12 | 0.233 |
| POP-BOM-LON-01 | 2 | AF41 | 2026-01-01T00:02:30Z | 4.8951 | 5.672 | 1.8522 | 1.0204 | 0.0 | 12 | 0.232 |
| POP-BOM-LON-01 | 3 | AF41 | 2026-01-01T00:01:30Z | 3.3876 | 4.1069 | 1.8542 | 1.35 | 0.0 | 12 | 0.232 |
| POP-BOM-FRA-02 | 3 | AF41 | 2026-01-01T00:04:30Z | 3.2581 | 3.8916 | 1.8348 | 1.2328 | 0.0 | 12 | 0.229 |
| POP-BOM-FRA-02 | 1 | AF41 | 2026-01-01T00:00:00Z | 38.0555 | 38.534 | 1.8053 | 1.3396 | 0.0 | 12 | 0.226 |

## Delay budget (mean of window means, ms)

| path_id | hop_seq | dscp_class | propagation_ms | serialization_ms | switching_ms | queueing_ms | worst_p999_ms |
|---|---|---|---|---|---|---|---|
| POP-BOM-FRA-02 | 1 | AF41 | 36.7287 | 6.4e-05 | 0.0139 | 0.2492 | 38.8527 |
| POP-BOM-FRA-02 | 1 | BE | 36.7287 | 0.000112 | 0.014 | 1.0088 | 44.2006 |
| POP-BOM-FRA-02 | 1 | EF | 36.7287 | 1.6e-05 | 0.014 | 0.04 | 37.1561 |
| POP-BOM-FRA-02 | 2 | AF41 | 3.428 | 6.4e-05 | 0.014 | 0.2546 | 5.4471 |
| POP-BOM-FRA-02 | 2 | BE | 3.428 | 0.000112 | 0.0141 | 1.0019 | 10.8023 |
| POP-BOM-FRA-02 | 2 | EF | 3.428 | 1.6e-05 | 0.014 | 0.0399 | 3.7556 |
| POP-BOM-FRA-02 | 3 | AF41 | 2.0568 | 0.00064 | 0.014 | 0.2474 | 3.928 |
| POP-BOM-FRA-02 | 3 | BE | 2.0568 | 0.00112 | 0.0139 | 1.0117 | 10.1161 |
| POP-BOM-FRA-02 | 3 | EF | 2.0568 | 0.00016 | 0.014 | 0.0406 | 2.4067 |
| POP-BOM-LON-01 | 1 | AF41 | 36.7287 | 6.4e-05 | 0.014 | 0.2481 | 38.9062 |
| POP-BOM-LON-01 | 1 | BE | 36.7287 | 0.000112 | 0.0141 | 0.9885 | 45.1017 |
| POP-BOM-LON-01 | 1 | EF | 36.7287 | 1.6e-05 | 0.014 | 0.0399 | 37.175 |
| POP-BOM-LON-01 | 2 | AF41 | 3.8198 | 6.4e-05 | 0.014 | 0.2495 | 5.672 |
| POP-BOM-LON-01 | 2 | BE | 3.8198 | 0.000112 | 0.0141 | 1.0002 | 11.0437 |
| POP-BOM-LON-01 | 2 | EF | 3.8198 | 1.6e-05 | 0.014 | 0.0393 | 4.1336 |
| POP-BOM-LON-01 | 3 | AF41 | 2.2527 | 0.00064 | 0.014 | 0.2502 | 4.1069 |
| POP-BOM-LON-01 | 3 | BE | 2.2527 | 0.00112 | 0.014 | 1.0112 | 9.5664 |
| POP-BOM-LON-01 | 3 | EF | 2.2527 | 0.00016 | 0.0139 | 0.0395 | 2.6084 |

## Evidence query (DuckDB)

Rebuild the database with `run-scenario clock_skew_flap --db audit.duckdb`, then run:

```sql
SELECT path_id, hop_seq, dscp_class,
       strftime(make_timestamp(window_start_us), '%Y-%m-%dT%H:%M:%SZ') AS window_start,
       delivered, p50_ms, p95_ms, p99_ms, p999_ms, p999_excess_ms,
       ipdv_p99_abs_ms, reorder_rate, loss_ratio, tail_loss_ratio, max_queue_depth,
       round(p999_excess_ms / (CASE dscp_class WHEN 'AF41' THEN 8.0 WHEN 'BE' THEN 40.0 WHEN 'EF' THEN 3.0 END), 3) AS budget_used
FROM window_metrics
WHERE scenario_id = 'clock_skew_flap'
ORDER BY budget_used DESC NULLS LAST, loss_ratio DESC,
         path_id, hop_seq, dscp_class, window_start
LIMIT 10
```

## Sign-off

| Role | Name | Date | Signature |
|---|---|---|---|
| NOC shift lead | | | |
| Backbone engineering | | | |
