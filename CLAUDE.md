# CLAUDE.md — Project 2: ETL/ELT Pipeline for the LMS Warehouse

**Companion to:** Part 7A — Data Warehousing & ETL
**Companion PDF:** `Part7A_Project2_ETL_ELT_Pipeline.pdf` (full architecture, code, and
conceptual walkthrough — this file is the *execution* plan; the PDF is the *reference*)
**Repo:** `github.com/DhruvJawalkar/LMS-Microservices-Part-7A-Project-2`
**Depends on:** Project 1 must be complete — this project loads into the
`book_dim` / `lending_fact` schema Project 1 created.

## Goal

Build both an ETL pipeline (open-source Python, standing in for Informatica's Secure
Agent — see Deep Dive (c) for the enterprise equivalent) and an ELT pipeline
(raw landing + in-warehouse SQL MERGE) that reconcile the LMS's operational data with
a publisher's JSON catalog feed, side by side. Demonstrate the same cross-source
category cleansing in both, measure the timing/cost tradeoff, and prove both are safe
to retry after a failure. Work phase by phase — do not skip ahead. Stop and report
status at the end of each phase before continuing.

---

## Repo Structure to Create

```
LMS-Microservices-Part-7A-Project-2/
├── README.md
├── category_map.csv
├── publisher_feed.json
├── etl/
│   ├── extract.py
│   ├── transform.py
│   └── load.py
├── elt/
│   ├── extract_raw.py
│   └── transform_load.sql
├── tests/
│   └── verify_no_duplicates.py
└── RESULTS.md          <- written at the end, captures actual numbers/output
```

---

## Phase 0: Environment Setup

**Do:**
1. Confirm Project 1's `lms_warehouse` dataset and tables exist and are queryable.
2. Confirm Python 3.10+ and `pip install google-cloud-bigquery pandas` succeed.
3. Confirm the LMS operational database (or its synthetic stand-in from Project 1's
   `data/books.csv`) is reachable/readable.

**Verify before continuing:**
- [ ] `bq ls lms_warehouse` succeeds and shows Project 1's tables
- [ ] `python3 -c "import google.cloud.bigquery, pandas"` runs with no import error

---

## Phase 1: Extract

**Do:**
1. Write `publisher_feed.json`: ~500 synthetic records with `isbn`, `title`,
   `raw_category`, using a **deliberately inconsistent** category vocabulary (see
   the companion PDF's Phase 1 for the exact example values). Include **one
   deliberately malformed record** (empty `title`) — this is required for Phase 4,
   do not "fix" it during Phase 1 or 2.
2. Write `etl/extract.py`: pulls the `books` table (from Project 1's loaded data or
   the LMS operational source) and `publisher_feed.json` to local Parquet. No
   transformation in this script — extraction only.
3. Write `elt/extract_raw.py`: loads the same two sources directly into BigQuery
   staging tables (`staging.books_raw`, `staging.publisher_feed_raw`), completely
   raw, no transformation.

**File checklist:**
- [ ] `publisher_feed.json` (with the malformed record included)
- [ ] `etl/extract.py`
- [ ] `elt/extract_raw.py`

**Verify before continuing:**
- [ ] `etl/extract.py` produces local Parquet files with the expected row counts
- [ ] `staging.books_raw` and `staging.publisher_feed_raw` exist in BigQuery with
      matching row counts to the source files
- [ ] Confirm the malformed record is present in both — it should NOT have been
      filtered out yet at this stage

---

## Phase 2: Transform

**Do:**
1. Write `category_map.csv` with the mapping table from the companion PDF's
   Phase 2 (publisher_category → mapped_category).
2. Write `etl/transform.py`: applies the category mapping, filters out records with
   null/empty `isbn` or `title`, and defaults any unmapped category to
   `'UNMAPPED - NEEDS REVIEW'` rather than dropping it.
3. Write `elt/transform_load.sql`: the equivalent logic as a `MERGE` statement
   against `staging.publisher_feed_raw`, joined to a `staging.category_map` table
   (load `category_map.csv` into BigQuery first).

**File checklist:**
- [ ] `category_map.csv`
- [ ] `etl/transform.py`
- [ ] `elt/transform_load.sql`
- [ ] `staging.category_map` loaded into BigQuery

**Verify before continuing:**
- [ ] Run `etl/transform.py` against the Phase 1 Parquet output — confirm the
      malformed record is excluded, and at least one row correctly resolves to
      `'UNMAPPED - NEEDS REVIEW'`
- [ ] Dry-run the `elt/transform_load.sql` MERGE and confirm the same two
      conditions hold (malformed record excluded, unmapped category flagged, not dropped)

---

## Phase 3: Load

**Do:**
1. Write `etl/load.py`: loads the transformed DataFrame from Phase 2 into
   `lms_warehouse.book_dim_etl_test` via the BigQuery client library.
2. Run the `elt/transform_load.sql` MERGE from Phase 2 against
   `lms_warehouse.book_dim_elt_test` — for the ELT leg, this MERGE **is** the load
   step, not a separate one.
3. Time both legs end-to-end (Phase 1 extract start through Phase 3 load complete)
   against the same 500-record feed.

**File checklist:**
- [ ] `etl/load.py`

**Verify before continuing:**
- [ ] `book_dim_etl_test` and `book_dim_elt_test` both contain the same set of
      clean records (same row count, same ISBNs — spot check a handful)
- [ ] Wall-clock timing recorded for both legs (write these numbers down now —
      they go into `RESULTS.md` in Phase 5)
- [ ] For the ELT leg, capture the MERGE's bytes-processed figure from the
      BigQuery job details

---

## Phase 4: Failure Handling Demo

**Do:**
1. In `etl/load.py`, wrap the load call in a retry-with-backoff loop that
   simulates a transient failure on the first attempt (see the companion PDF's
   Phase 4.1 for the exact pattern), then succeeds on retry.
2. For the ELT leg, simulate a partial failure by running the Phase 2 MERGE
   against only the first half of `staging.publisher_feed_raw`, then re-run the
   **full, unmodified** MERGE statement from Phase 2 as the "retry."
3. Write `tests/verify_no_duplicates.py`: queries both `book_dim_etl_test` and
   `book_dim_elt_test` for any `isbn` appearing more than once, and fails loudly
   if it finds any.

**File checklist:**
- [ ] `etl/load.py` updated with retry/backoff logic
- [ ] `tests/verify_no_duplicates.py`

**Verify before continuing (this phase is the most important checkpoint in the
whole project — do not skip any of these):**
- [ ] After the simulated ETL failure + retry, `tests/verify_no_duplicates.py`
      returns zero duplicates for `book_dim_etl_test`
- [ ] After the simulated ELT partial-run + full retry, the same script returns
      zero duplicates for `book_dim_elt_test`
- [ ] The malformed record is still excluded from both tables after all retries
      (retries should never resurrect a record that was correctly filtered out)

If either duplicate check fails, do not proceed to Phase 5 — go back and fix the
load logic. A duplicate here means the retry logic is not actually idempotent.

---

## Phase 5: Wrap-Up

**Do:**
Write `RESULTS.md` summarizing: row counts loaded by each leg, wall-clock timing for
each leg, the ELT MERGE's bytes-processed figure, confirmation that both
duplicate-check tests passed, and any deviations from this plan made during
implementation. Write `README.md` with setup/run instructions.

**File checklist:**
- [ ] `RESULTS.md`
- [ ] `README.md`

**Final verification (all should be true before calling this project done):**
- [ ] Every phase's checklist above is checked off
- [ ] `RESULTS.md` contains actual measured numbers, not placeholders
- [ ] `tests/verify_no_duplicates.py` passes when run fresh against both tables
- [ ] Re-running the entire pipeline (Phases 1–4) from a clean staging dataset
      reproduces the same verification results
