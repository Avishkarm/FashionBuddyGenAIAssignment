-- TASK-6: Search query logging tables (SQLite)

-- One row per search: the query and when it was made (UTC)
CREATE TABLE IF NOT EXISTS search_queries (
    query_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    query_text    TEXT    NOT NULL,
    searched_at   TEXT    NOT NULL,
    result_count  INTEGER NOT NULL,
    latency_ms    INTEGER NOT NULL
);

-- The products returned for each search, in rank order
CREATE TABLE IF NOT EXISTS search_results (
    query_id      INTEGER NOT NULL REFERENCES search_queries (query_id),
    rank          INTEGER NOT NULL,
    product_id    TEXT    NOT NULL,
    product_name  TEXT,
    similarity    REAL,
    PRIMARY KEY (query_id, rank)
);

-- User feedback on a search. product_id is empty when it covers the whole search.
CREATE TABLE IF NOT EXISTS search_feedback (
    feedback_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    query_id      INTEGER NOT NULL REFERENCES search_queries (query_id),
    product_id    TEXT,
    rating        TEXT    NOT NULL CHECK (rating IN ('helpful', 'not_helpful')),
    comment       TEXT,
    created_at    TEXT    NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_queries_time ON search_queries (searched_at);
CREATE INDEX IF NOT EXISTS idx_feedback_query ON search_feedback (query_id);
