# ETL/ELT Pipeline for the LMS Warehouse — Part 7A, Project 2

Companion project to **Part 7A — Data Warehousing & ETL** of *Developing Intuition on
Building Blocks — for Systems Design*. Builds two parallel integration pipelines that
reconcile the LMS's own book categories against a publisher's JSON catalog feed's
inconsistent category vocabulary, into the `book_dim` schema
[Project 1](../project-1-code-repo) created — one leg as a lightweight open-source
ETL pipeline (Python, standing in for Informatica's Secure Agent), the other as an
ELT pipeline (raw landing + in-warehouse SQL `MERGE`) — and compares them head to head.

Full architecture, code walkthrough, and conceptual background live in
[`Part7A_Project2_ETL_ELT_Pipeline.pdf`](./Part7A_Project2_ETL_ELT_Pipeline.pdf).
[`CLAUDE.md`](./CLAUDE.md) is the phase-by-phase execution plan this repo follows.

## What this project demonstrates

- The same cross-source category-taxonomy cleansing implemented twice: once in
  Python (ETL) and once in a BigQuery `MERGE` statement (ELT), against the same
  500-record synthetic publisher feed
- A side-by-side timing and bytes-processed comparison between the two legs
- Retry-with-backoff on the ETL leg and an idempotent re-run of the ELT `MERGE`,
  both proven to be safe against a simulated mid-pipeline failure — no duplicate
  rows, no resurrected records that should have been filtered out
- Handling of "dirty" cross-source data: a malformed record (empty title) that
  must be excluded, and unmapped categories that must be flagged
  (`'UNMAPPED - NEEDS REVIEW'`) rather than silently dropped or defaulted

## Repo structure

```
├── CLAUDE.md                                # phased execution plan
├── Part7A_Project2_ETL_ELT_Pipeline.pdf      # architecture / code reference
├── data/
│   └── books.csv                            # LMS operational source stand-in (Project 1's synthetic data)
├── publisher_feed.json                      # synthetic publisher feed (500 records, incl. 1 malformed)
├── category_map.csv                          # publisher_category -> mapped_category lookup (Phase 2)
├── etl/
│   ├── extract.py                            # ETL leg: pull books + feed to local Parquet
│   ├── transform.py                          # ETL leg: category mapping, cleansing (Phase 2)
│   └── load.py                               # ETL leg: load to BigQuery, with retry/backoff (Phase 3/4)
├── elt/
│   ├── extract_raw.py                        # ELT leg: land both sources raw into BigQuery staging
│   └── transform_load.sql                    # ELT leg: the MERGE statement (transform + load) (Phase 2)
├── tests/
│   └── verify_no_duplicates.py               # duplicate-ISBN check on both target tables (Phase 4)
└── RESULTS.md                                # timing/bytes-processed comparison, verification outcomes
```

## Project status

This project is implemented phase by phase, per `CLAUDE.md`. Current status:

| Phase | Description | Status |
|---|---|---|
| 0 | Environment setup (Python + `pandas`/`google-cloud-bigquery`, GCP access) | Python deps verified; no live BigQuery/`gcloud` in this environment — deferred, same as Project 1 |
| 1 | Extract: synthetic publisher feed + both extraction paths | **Done** |
| 2 | Transform: category-mapping logic (Python + SQL `MERGE`) | Pending |
| 3 | Load: both legs into `book_dim_etl_test` / `book_dim_elt_test`, timed | Pending |
| 4 | Failure-handling demo: retry/backoff, idempotent `MERGE` re-run, duplicate check | Pending |
| 5 | Wrap-up (`RESULTS.md`) | Pending |

## How to run

### Phase 0 — environment

```bash
pip install google-cloud-bigquery pandas pyarrow
```

Requires a GCP project with BigQuery enabled and Project 1's `lms_warehouse` dataset
already created, for the BigQuery-dependent steps in later phases.

### Phase 1 — extract

`publisher_feed.json` is already generated (500 synthetic records, seeded, including
one deliberately malformed record with an empty `title`). `data/books.csv` is a
snapshot of Project 1's synthetic books table, used here as the local stand-in for
the LMS operational database.

ETL leg — extract both sources to local Parquet:

```bash
python etl/extract.py
```

Writes `etl/staging/books.parquet` and `etl/staging/publisher_feed.parquet`.

ELT leg — land both sources raw into BigQuery staging tables:

```bash
python elt/extract_raw.py
```

Loads `staging.books_raw` and `staging.publisher_feed_raw` (requires GCP
credentials with BigQuery write access; not run against live BigQuery in this
environment — see Phase 0 status above).

### Phases 2–5

Not yet implemented in this repo. Once added, this section will be updated with:

- Phase 2: running `etl/transform.py` against the Phase 1 Parquet output, and
  dry-running `elt/transform_load.sql`'s `MERGE` after loading `category_map.csv`
  into `staging.category_map`
- Phase 3: running `etl/load.py` and the Phase 2 `MERGE` for real, with wall-clock
  timing and BigQuery bytes-processed captured for both legs
- Phase 4: triggering the simulated ETL retry and ELT partial-run + full retry,
  then running `tests/verify_no_duplicates.py` against both target tables
- Phase 5: see `RESULTS.md` for actual numbers once the full pipeline has run

## Outcomes

Once all phases are complete, `RESULTS.md` will capture:

- Row counts loaded by each leg into `book_dim_etl_test` and `book_dim_elt_test`
- Wall-clock timing for each leg, extract through load
- The ELT leg's `MERGE` bytes-processed figure
- Confirmation that `tests/verify_no_duplicates.py` finds zero duplicate ISBNs in
  both target tables after the simulated failure + retry
- Confirmation that the malformed record and unmapped-category handling survive
  retries unchanged
- Any deviations from the `CLAUDE.md` plan made during implementation (e.g. this
  repo carries its own `data/books.csv` snapshot rather than a live LMS connection,
  since no generator script exists in this repo)

Until then, this README reflects the plan and the current (Phase 1) implementation
state — see the status table above.
