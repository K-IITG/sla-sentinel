"""DuckDB window aggregation: delay percentiles, IPDV, reordering, loss, queues.

Windows are 30 s (policy ``window_seconds``) and do not overlap. Overlapping
windows would let one spike appear in several adjacent rows and so defeat the
consecutive-window debounce in ``acceptance.py``.
"""

from __future__ import annotations

import duckdb

HOP_METRICS_SQL = """
INSERT INTO window_metrics
WITH base AS (
    SELECT *,
           (origin_ts_us // $window_us) * $window_us AS window_start_us,
           tx_ts_us + CAST(round(delay_ms * 1000) AS BIGINT) AS arrival_us
    FROM telemetry_events
    WHERE scenario_id = $scenario_id
),
-- RFC 3393: delay difference between consecutive packets of one stream.
-- Pairs broken by loss or quarantine are left out.
ipdv AS (
    SELECT event_id,
           CASE WHEN seq = lag(seq) OVER w + 1
                THEN abs(delay_ms - lag(delay_ms) OVER w) END AS ipdv_ms
    FROM base
    WINDOW w AS (PARTITION BY path_id, hop_seq, dscp_class, flow_id ORDER BY seq)
),
-- RFC 4737: a packet is reordered if a later sequence number arrived before it.
reorder AS (
    SELECT event_id,
           coalesce(seq < max(seq) OVER (
               PARTITION BY path_id, hop_seq, dscp_class, flow_id
               ORDER BY arrival_us, seq
               ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING), FALSE) AS reordered
    FROM base WHERE NOT dropped
),
hop_bytes AS (
    SELECT path_id, hop_seq, window_start_us,
           coalesce(sum(packet_bytes) FILTER (WHERE dscp_class = 'BE'), 0)
               / sum(packet_bytes) AS be_byte_share
    FROM base GROUP BY ALL
),
agg AS (
    SELECT b.path_id, b.hop_seq, b.dscp_class, b.window_start_us,
           count(*) AS offered,
           count(*) FILTER (WHERE NOT b.dropped) AS delivered,
           quantile_cont(b.delay_ms, 0.50)  AS p50_ms,
           quantile_cont(b.delay_ms, 0.95)  AS p95_ms,
           quantile_cont(b.delay_ms, 0.99)  AS p99_ms,
           quantile_cont(b.delay_ms, 0.999) AS p999_ms,
           quantile_cont(b.delay_ms - b.propagation_ms, 0.999) AS p999_excess_ms,
           avg(i.ipdv_ms) AS ipdv_mean_abs_ms,
           quantile_cont(i.ipdv_ms, 0.99) AS ipdv_p99_abs_ms,
           avg(CASE WHEN b.dropped THEN NULL WHEN r.reordered THEN 1.0 ELSE 0.0 END)
               AS reorder_rate,
           count(*) FILTER (WHERE b.dropped) / count(*) AS loss_ratio,
           count(*) FILTER (WHERE b.drop_reason = 'tail_drop') / count(*) AS tail_loss_ratio,
           max(b.queue_depth_pkts) AS max_queue_depth,
           avg(b.propagation_ms) FILTER (WHERE NOT b.dropped) AS mean_propagation_ms,
           avg(b.serialization_ms) FILTER (WHERE NOT b.dropped) AS mean_serialization_ms,
           avg(b.switching_ms) AS mean_switching_ms,
           avg(b.queueing_ms) AS mean_queueing_ms
    FROM base b
    JOIN ipdv i USING (event_id)
    LEFT JOIN reorder r USING (event_id)
    GROUP BY ALL
)
SELECT $scenario_id, a.path_id, a.hop_seq, a.dscp_class, a.window_start_us,
       a.offered, a.delivered,
       round(a.p50_ms, 4), round(a.p95_ms, 4), round(a.p99_ms, 4), round(a.p999_ms, 4),
       round(a.p999_excess_ms, 4), round(a.ipdv_mean_abs_ms, 4),
       round(a.ipdv_p99_abs_ms, 4), round(a.reorder_rate, 6), round(a.loss_ratio, 6),
       round(a.tail_loss_ratio, 6), a.max_queue_depth, round(h.be_byte_share, 4),
       round(a.mean_propagation_ms, 4), round(a.mean_serialization_ms, 6),
       round(a.mean_switching_ms, 4), round(a.mean_queueing_ms, 4)
FROM agg a
JOIN hop_bytes h USING (path_id, hop_seq, window_start_us)
ORDER BY a.path_id, a.hop_seq, a.dscp_class, a.window_start_us
"""

PATH_METRICS_SQL = """
INSERT INTO path_window_metrics
WITH packets AS (
    SELECT path_id, dscp_class, flow_id, seq,
           (min(origin_ts_us) // $window_us) * $window_us AS window_start_us,
           sum(delay_ms ORDER BY hop_seq) AS e2e_ms
    FROM telemetry_events
    WHERE scenario_id = $scenario_id AND NOT dropped
    GROUP BY path_id, dscp_class, flow_id, seq
    HAVING count(*) = max(hop_count)
)
SELECT $scenario_id, path_id, dscp_class, window_start_us, count(*),
       round(quantile_cont(e2e_ms, 0.50), 4),
       round(quantile_cont(e2e_ms, 0.99), 4),
       round(quantile_cont(e2e_ms, 0.999), 4)
FROM packets
GROUP BY path_id, dscp_class, window_start_us
ORDER BY path_id, dscp_class, window_start_us
"""


def compute_windows(
    con: duckdb.DuckDBPyConnection, scenario_id: str, window_seconds: int
) -> int:
    """Rebuild both metric tables for a scenario; returns the per-hop row count."""
    params = {"scenario_id": scenario_id, "window_us": window_seconds * 1_000_000}
    con.execute("BEGIN")
    try:
        for table in ("window_metrics", "path_window_metrics"):
            con.execute(f"DELETE FROM {table} WHERE scenario_id = ?", [scenario_id])
        con.execute(HOP_METRICS_SQL, params)
        con.execute(PATH_METRICS_SQL, params)
        con.execute("COMMIT")
    except Exception:
        con.execute("ROLLBACK")
        raise
    row = con.execute(
        "SELECT count(*) FROM window_metrics WHERE scenario_id = ?", [scenario_id]
    ).fetchone()
    return int(row[0]) if row else 0
