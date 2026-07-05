"""ETL leg, extract step: pulls the books table and the publisher JSON feed to
local Parquet. No transformation happens here — that's Phase 2's job.
"""
import json
import pathlib

import pandas as pd

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
BOOKS_CSV = REPO_ROOT / "data" / "books.csv"
PUBLISHER_FEED_JSON = REPO_ROOT / "publisher_feed.json"
STAGING_DIR = REPO_ROOT / "etl" / "staging"

BOOKS_PARQUET = STAGING_DIR / "books.parquet"
PUBLISHER_FEED_PARQUET = STAGING_DIR / "publisher_feed.parquet"


def extract_books() -> pd.DataFrame:
    """LMS operational source stand-in (Project 1's synthetic books.csv)."""
    return pd.read_csv(BOOKS_CSV)


def extract_publisher_feed() -> pd.DataFrame:
    with open(PUBLISHER_FEED_JSON) as f:
        records = json.load(f)
    return pd.DataFrame.from_records(records)


def main():
    STAGING_DIR.mkdir(parents=True, exist_ok=True)

    books_df = extract_books()
    books_df.to_parquet(BOOKS_PARQUET, index=False)
    print(f"books: {len(books_df)} rows -> {BOOKS_PARQUET}")

    publisher_df = extract_publisher_feed()
    publisher_df.to_parquet(PUBLISHER_FEED_PARQUET, index=False)
    print(f"publisher_feed: {len(publisher_df)} rows -> {PUBLISHER_FEED_PARQUET}")


if __name__ == "__main__":
    main()
