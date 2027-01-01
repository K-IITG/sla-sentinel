-- DuckDB schema for the offline / CI audit engine. Never deployed to the web tier.
-- DuckDB has no declarative table partitioning: every table is keyed by
-- scenario_id first, and scans are pruned by DuckDB's min/max zone maps.

CREATE TABLE IF NOT EXISTS telemetry_events (
    event_id          VARCHAR NOT NULL,
    scenario_id       VARCHAR NOT NULL,
    path_id           VARCHAR NOT NULL,
    hop_seq           INTEGER NOT NULL,
    hop_count         INTEGER NOT NULL,
    node_from         VARCHAR NOT NULL,
    node_to           VARCHAR NOT NULL,
    dscp_class        VARCHAR NOT NULL,
    flow_id           INTEGER NOT NULL,
    seq               BIGINT  NOT NULL,
    origin_ts_us      BIGINT  NOT NULL,
    tx_ts_us          BIGINT  NOT NULL,
    packet_bytes      INTEGER NOT NULL,
    link_rate_gbps    DOUBLE  NOT NULL,
    link_km           DOUBLE  NOT NULL,
    propagation_ms    DOUBLE  NOT NULL,
    serialization_ms  DOUBLE  NOT NULL,
    switching_ms      DOUBLE,
    queueing_ms       DOUBLE,
    delay_ms          DOUBLE,
    queue_depth_pkts  INTEGER NOT NULL,
    dropped           BOOLEAN NOT NULL,
    drop_reason       VARCHAR,
    clock_skew_ms     DOUBLE  NOT NULL,
    row_sha256        VARCHAR NOT NULL,
    PRIMARY KEY (scenario_id, event_id)
);

CREATE TABLE IF NOT EXISTS quarantine_events (
    scenario_id    VARCHAR NOT NULL,
    quarantine_id  VARCHAR NOT NULL,
    source         VARCHAR NOT NULL,
    line_no        BIGINT  NOT NULL,
    reason_code    VARCHAR NOT NULL,
    detail         VARCHAR NOT NULL,
    raw_payload    VARCHAR NOT NULL,
    PRIMARY KEY (scenario_id, quarantine_id)
);

CREATE INDEX IF NOT EXISTS idx_quarantine_reason
    ON quarantine_events (scenario_id, reason_code);

-- Per-hop metrics. path_window_metrics below holds the end-to-end view.
CREATE TABLE IF NOT EXISTS window_metrics (
    scenario_id           VARCHAR NOT NULL,
    path_id               VARCHAR NOT NULL,
    hop_seq               INTEGER NOT NULL,
    dscp_class            VARCHAR NOT NULL,
    window_start_us       BIGINT  NOT NULL,
    offered               BIGINT  NOT NULL,
    delivered             BIGINT  NOT NULL,
    p50_ms                DOUBLE,
    p95_ms                DOUBLE,
    p99_ms                DOUBLE,
    p999_ms               DOUBLE,
    p999_excess_ms        DOUBLE,
    ipdv_mean_abs_ms      DOUBLE,
    ipdv_p99_abs_ms       DOUBLE,
    reorder_rate          DOUBLE,
    loss_ratio            DOUBLE  NOT NULL,
    tail_loss_ratio       DOUBLE  NOT NULL,
    max_queue_depth       INTEGER NOT NULL,
    be_byte_share         DOUBLE  NOT NULL,
    mean_propagation_ms   DOUBLE,
    mean_serialization_ms DOUBLE,
    mean_switching_ms     DOUBLE,
    mean_queueing_ms      DOUBLE,
    PRIMARY KEY (scenario_id, path_id, hop_seq, dscp_class, window_start_us)
);

CREATE TABLE IF NOT EXISTS path_window_metrics (
    scenario_id      VARCHAR NOT NULL,
    path_id          VARCHAR NOT NULL,
    dscp_class       VARCHAR NOT NULL,
    window_start_us  BIGINT  NOT NULL,
    complete_packets BIGINT  NOT NULL,
    e2e_p50_ms       DOUBLE  NOT NULL,
    e2e_p99_ms       DOUBLE  NOT NULL,
    e2e_p999_ms      DOUBLE  NOT NULL,
    PRIMARY KEY (scenario_id, path_id, dscp_class, window_start_us)
);
