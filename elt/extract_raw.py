"""ELT leg, extract step: lands the same two sources directly into BigQuery
staging tables, completely raw. No transformation applied at all.
"""
import json
import os
import pathlib

import pandas as pd
from google.cloud import bigquery

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
BOOKS_CSV = REPO_ROOT / "data" / "books.csv"
PUBLISHER_FEED_JSON = REPO_ROOT / "publisher_feed.json"

PROJECT_ID = os.environ.get("GOOGLE_CLOUD_PROJECT")
STAGING_DATASET = "staging"
BOOKS_RAW_TABLE = f"{STAGING_DATASET}.books_raw"
PUBLISHER_FEED_RAW_TABLE = f"{STAGING_DATASET}.publisher_feed_raw"


def extract_books_raw() -> pd.DataFrame:
    return pd.read_csv(BOOKS_CSV)


def extract_publisher_feed_raw() -> pd.DataFrame:
    with open(PUBLISHER_FEED_JSON) as f:
        records = json.load(f)
    return pd.DataFrame.from_records(records)


def load_raw(client: bigquery.Client, df: pd.DataFrame, table_id: str) -> int:
    job_config = bigquery.LoadJobConfig(write_disposition="WRITE_TRUNCATE")
    job = client.load_table_from_dataframe(df, table_id, job_config=job_config)
    job.result()
    return job.output_rows


def main():
    client = bigquery.Client(project=PROJECT_ID)

    books_df = extract_books_raw()
    books_rows = load_raw(client, books_df, BOOKS_RAW_TABLE)
    print(f"books_raw: {books_rows} rows -> {BOOKS_RAW_TABLE}")

    publisher_df = extract_publisher_feed_raw()
    publisher_rows = load_raw(client, publisher_df, PUBLISHER_FEED_RAW_TABLE)
    print(f"publisher_feed_raw: {publisher_rows} rows -> {PUBLISHER_FEED_RAW_TABLE}")


if __name__ == "__main__":
    main()
