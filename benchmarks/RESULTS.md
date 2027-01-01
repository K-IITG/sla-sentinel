# CPU benchmark

Measured on one machine; rerun on yours before quoting these figures.

- Host: Linux x86_64, 2 CPUs
- Python 3.13.18, DuckDB 2.0.1 (1 thread)

| Measure | Value |
|---|---|
| Rows | 259,200 |
| Generation to JSONL | 98,213 rows/s |
| Validated JSONL ingestion | 33,760 rows/s |
| Idempotent replay | 35,549 rows/s |
| Window rows produced | 216 |
| Window query, median of 5 | 488 ms |
| Window query, worst of 5 | 532 ms |
| Peak RSS of the whole run | 608 MiB |
