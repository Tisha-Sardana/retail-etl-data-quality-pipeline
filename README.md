# Retail Sales ETL & Data Quality Pipeline

A small end-to-end data engineering pipeline: messy raw CSVs → cleaned,
deduplicated, referentially-valid tables → a star-schema warehouse in
SQLite → automated data quality checks. Built to practice the core DE
loop (extract → transform → load → validate) with realistic source-data
defects, not a clean textbook dataset.

## Why this exists

Most "data analyst" portfolio projects start from a dataset that's already
clean. This one deliberately starts from raw data that looks like what a
real ingestion job receives: duplicate rows, inconsistent date formats,
inconsistent casing/whitespace, missing values, and foreign keys that
don't resolve. The point of the project is the pipeline logic that
detects and handles those defects, not the underlying business questions.

## Architecture

```
raw_data/*.csv  (messy, simulated source)
      |
      v
[ extract.py ]   -- reads raw files as-is, no cleaning, just logging
      |
      v
[ transform.py ] -- dedupe, date-format normalization, whitespace/casing
      |             fixes, missing-value handling (flag + documented
      |             imputation), orphaned-FK quarantine
      v
[ load.py ]      -- writes into a star schema (dim_customer, dim_product,
      |             dim_date, fact_orders) in SQLite; orphaned rows go to
      |             quarantine_orders instead of being silently dropped
      v
[ data_quality.py ] -- 7 automated checks (dupes, nulls, referential
                        integrity, negative values, normalization) against
                        the loaded warehouse; produces a pass/fail report
```

`run_pipeline.py` orchestrates all four stages in sequence and logs each
stage's row counts and defect-handling decisions to `output/pipeline_run.log`.

## Data quality checks

| Check | What it catches |
|---|---|
| `no_duplicate_order_ids` | Upstream re-sends / retry duplicates |
| `no_null_quantity_in_facts` | Incomplete source rows |
| `no_orphaned_customer_fk` | Facts referencing a customer that doesn't exist |
| `no_orphaned_product_fk` | Facts referencing a product that doesn't exist |
| `no_negative_line_totals` | Downstream calculation errors |
| `status_values_are_normalized` | Inconsistent casing/whitespace slipping through |
| `fact_orders_row_count_positive` | Empty-load sanity check |

Current run: **7/7 checks pass** — see `output/data_quality_report.md`.

## Design decisions worth explaining in an interview

- **Quarantine, don't drop.** Rows with unresolvable foreign keys are
  written to `quarantine_orders` instead of being silently discarded, so
  no data disappears without a trace.
- **Flag before imputing.** Missing quantities are flagged in a boolean
  column *before* imputation (median fill), so the imputation is visible
  and auditable rather than hidden.
- **Date parsing tries known formats explicitly** rather than trusting
  `pandas` to infer format, because silent date misparsing is a common
  source of quiet data corruption.
- **`dim_date` is generated, not derived per-query**, so every query that
  needs "day of week" or "quarter" logic gets it from one place.

## How to run

```bash
python3 generate_raw_data.py   # creates raw_data/*.csv (messy, simulated)
python3 run_pipeline.py        # extract -> transform -> load -> data quality
python3 tests/test_pipeline.py # sanity tests against the loaded warehouse
```

## Tools used

Python, pandas, SQLite, logging — deliberately minimal dependencies so the
pipeline logic (not the tooling) is what's on display.
