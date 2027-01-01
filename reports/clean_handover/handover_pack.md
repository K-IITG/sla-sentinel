# NOC Handover Pack: `clean_handover`

## Verdict: PASS

- no sustained breach

- Policy version: `2027.1`
- Policy SHA-256: `e99607d290b4755c7bc902dbff221c2f0f62c254366b27ecee6b883335af63c5`
- Evidence SHA-256: `1cccfd3300b9c4f502abc09a929894201713100a800e1213ce9e8d7a912bc8cd`
- Report SHA-256: `a40c28380c643fe9f82a4593d9b702484405d810481b8ea9b325ee3fab39498f`
- Events accepted / quarantined: 259200 / 0
- Windows evaluated: 216 (30 s, breach needs 3 adjacent)
- QoS starvation windows: 0

## Warnings

_None._

## Sustained breaches

_None._

## Debounced transients (not counted)

_None._

## Worst offending windows

`budget_used` is p99.9 excess over propagation divided by the class limit.

| path_id | hop_seq | dscp_class | window_start | p99_ms | p999_ms | p999_excess_ms | ipdv_p99_abs_ms | loss_ratio | max_queue_depth | budget_used |
|---|---|---|---|---|---|---|---|---|---|---|
| POP-BOM-FRA-02 | 3 | AF41 | 2026-01-01T00:05:00Z | 3.241 | 4.3709 | 2.3141 | 1.1451 | 0.0 | 12 | 0.289 |
| POP-BOM-FRA-02 | 1 | AF41 | 2026-01-01T00:04:00Z | 37.9902 | 38.7977 | 2.069 | 1.2752 | 0.0 | 12 | 0.259 |
| POP-BOM-FRA-02 | 2 | AF41 | 2026-01-01T00:02:30Z | 4.6266 | 5.4542 | 2.0262 | 1.2515 | 0.0 | 12 | 0.253 |
| POP-BOM-FRA-02 | 2 | AF41 | 2026-01-01T00:04:30Z | 4.6299 | 5.4407 | 2.0127 | 1.3679 | 0.0 | 12 | 0.252 |
| POP-BOM-LON-01 | 1 | AF41 | 2026-01-01T00:05:30Z | 37.8896 | 38.7476 | 2.0189 | 1.1454 | 0.0 | 12 | 0.252 |
| POP-BOM-FRA-02 | 3 | AF41 | 2026-01-01T00:01:00Z | 3.4298 | 4.0274 | 1.9706 | 1.3272 | 0.0 | 12 | 0.246 |
| POP-BOM-LON-01 | 1 | AF41 | 2026-01-01T00:03:00Z | 37.8765 | 38.692 | 1.9633 | 1.1072 | 0.0 | 12 | 0.245 |
| POP-BOM-LON-01 | 3 | AF41 | 2026-01-01T00:04:30Z | 3.395 | 4.2113 | 1.9586 | 1.1153 | 0.0 | 12 | 0.245 |
| POP-BOM-LON-01 | 2 | AF41 | 2026-01-01T00:01:30Z | 5.0528 | 5.7521 | 1.9323 | 1.1511 | 0.0 | 12 | 0.242 |
| POP-BOM-FRA-02 | 1 | AF41 | 2026-01-01T00:01:30Z | 37.8758 | 38.6463 | 1.9176 | 1.1911 | 0.0 | 12 | 0.24 |

## Delay budget (mean of window means, ms)

| path_id | hop_seq | dscp_class | propagation_ms | serialization_ms | switching_ms | queueing_ms | worst_p999_ms |
|---|---|---|---|---|---|---|---|
| POP-BOM-FRA-02 | 1 | AF41 | 36.7287 | 6.4e-05 | 0.014 | 0.25 | 38.7977 |
| POP-BOM-FRA-02 | 1 | BE | 36.7287 | 0.000112 | 0.014 | 0.9909 | 44.6164 |
| POP-BOM-FRA-02 | 1 | EF | 36.7287 | 1.6e-05 | 0.014 | 0.0399 | 37.1987 |
| POP-BOM-FRA-02 | 2 | AF41 | 3.428 | 6.4e-05 | 0.014 | 0.2497 | 5.4542 |
| POP-BOM-FRA-02 | 2 | BE | 3.428 | 0.000112 | 0.014 | 0.9877 | 10.2617 |
| POP-BOM-FRA-02 | 2 | EF | 3.428 | 1.6e-05 | 0.014 | 0.0403 | 3.8554 |
| POP-BOM-FRA-02 | 3 | AF41 | 2.0568 | 0.00064 | 0.0141 | 0.2503 | 4.3709 |
| POP-BOM-FRA-02 | 3 | BE | 2.0568 | 0.00112 | 0.014 | 0.98 | 9.6308 |
| POP-BOM-FRA-02 | 3 | EF | 2.0568 | 0.00016 | 0.014 | 0.0407 | 2.3907 |
| POP-BOM-LON-01 | 1 | AF41 | 36.7287 | 6.4e-05 | 0.014 | 0.2534 | 38.7476 |
| POP-BOM-LON-01 | 1 | BE | 36.7287 | 0.000112 | 0.014 | 0.9947 | 44.7278 |
| POP-BOM-LON-01 | 1 | EF | 36.7287 | 1.6e-05 | 0.014 | 0.0399 | 37.2037 |
| POP-BOM-LON-01 | 2 | AF41 | 3.8198 | 6.4e-05 | 0.014 | 0.2495 | 5.7521 |
| POP-BOM-LON-01 | 2 | BE | 3.8198 | 0.000112 | 0.014 | 0.9941 | 11.3038 |
| POP-BOM-LON-01 | 2 | EF | 3.8198 | 1.6e-05 | 0.0141 | 0.0398 | 4.145 |
| POP-BOM-LON-01 | 3 | AF41 | 2.2527 | 0.00064 | 0.014 | 0.2458 | 4.2113 |
| POP-BOM-LON-01 | 3 | BE | 2.2527 | 0.00112 | 0.014 | 1.0092 | 10.2768 |
| POP-BOM-LON-01 | 3 | EF | 2.2527 | 0.00016 | 0.014 | 0.0401 | 2.5817 |

## Evidence query (DuckDB)

Rebuild the database with `run-scenario clean_handover --db audit.duckdb`, then run:

```sql
SELECT path_id, hop_seq, dscp_class,
       strftime(make_timestamp(window_start_us), '%Y-%m-%dT%H:%M:%SZ') AS window_start,
       delivered, p50_ms, p95_ms, p99_ms, p999_ms, p999_excess_ms,
       ipdv_p99_abs_ms, reorder_rate, loss_ratio, tail_loss_ratio, max_queue_depth,
       round(p999_excess_ms / (CASE dscp_class WHEN 'AF41' THEN 8.0 WHEN 'BE' THEN 40.0 WHEN 'EF' THEN 3.0 END), 3) AS budget_used
FROM window_metrics
WHERE scenario_id = 'clean_handover'
ORDER BY budget_used DESC NULLS LAST, loss_ratio DESC,
         path_id, hop_seq, dscp_class, window_start
LIMIT 10
```

## Sign-off

| Role | Name | Date | Signature |
|---|---|---|---|
| NOC shift lead | | | |
| Backbone engineering | | | |
