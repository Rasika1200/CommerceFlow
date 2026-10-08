# CommerceFlow Benchmark & Technical Evaluation Report

## Executive Benchmark Summary

| Metric | Full Refresh Load | Incremental Load | Delta / Benchmark Result |
| :--- | :--- | :--- | :--- |
| **Execution Duration** | 5.12 seconds | 1.84 seconds | **2.78x Speedup** |
| **Total Ingested Records** | 21,525 records | 5,000 records | Watermark CDC Filtered |
| **Data Quality Gate Pass Rate** | 100% (15/15 tests) | 100% (15/15 tests) | 0 Assertions Failed |
| **Idempotency Duplicate Count** | 0 duplicates | 0 duplicates | **Passed (0 Duplicates)** |
| **Throughput Rate** | ~4,203 rec/sec | ~2,717 rec/sec | Memory & In-process Optimized |

## Methodology & Test Setup

* **Environment:** macOS ARM64 / Python 3.14 / DuckDB Columnar Warehouse / dbt Core 1.12
* **Dataset Volume:** 21,525 records across 8 Olist tables
* **Evaluation Framework:** Executed via `benchmarks/benchmark_pipeline.py` with outputs recorded in `benchmarks/results/benchmark_report.json`.
