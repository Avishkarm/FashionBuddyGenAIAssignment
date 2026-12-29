"""TASK-6: Store search queries, returned products and user feedback in SQLite."""

import sqlite3
from contextlib import closing
from datetime import datetime, timezone

from pipelines import config

SCHEMA_FILE = config.BASE_DIR / "SQL" / "search_log_schema.sql"
RATINGS = ("helpful", "not_helpful")


def connect():
    """Open the log database, creating the tables on first use."""
    config.SEARCH_LOG_DB.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(config.SEARCH_LOG_DB, timeout=30)
    connection.execute("PRAGMA foreign_keys = ON")
    connection.executescript(SCHEMA_FILE.read_text(encoding="utf-8"))
    return connection


def _now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def log_search(query, products, latency_ms):
    """Save a search and the products it returned. Returns the query_id."""
    with closing(connect()) as connection, connection:
        query_id = connection.execute(
            "INSERT INTO search_queries "
            "(query_text, searched_at, result_count, latency_ms) VALUES (?, ?, ?, ?)",
            (query, _now(), len(products), latency_ms),
        ).lastrowid
        connection.executemany(
            "INSERT INTO search_results "
            "(query_id, rank, product_id, product_name, similarity) "
            "VALUES (?, ?, ?, ?, ?)",
            [
                (query_id, rank, p["_id"], p.get("name"), p.get("$similarity"))
                for rank, p in enumerate(products, start=1)
            ],
        )
    return query_id


def log_feedback(query_id, rating, product_id=None, comment=None):
    """Save the user's feedback on a search, or on one product in it."""
    if rating not in RATINGS:
        raise ValueError(f"rating must be one of {RATINGS}")
    with closing(connect()) as connection, connection:
        connection.execute(
            "INSERT INTO search_feedback "
            "(query_id, product_id, rating, comment, created_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (query_id, product_id, rating, comment, _now()),
        )
