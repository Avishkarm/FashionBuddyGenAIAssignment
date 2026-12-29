-- TASK-6: Reports on the search log.
-- Run with: python scripts/search_log_report.py

-- name: Recent searches with products and feedback
SELECT
    q.query_id,
    q.searched_at,
    q.query_text,
    (SELECT GROUP_CONCAT(product_id, ', ')
       FROM (SELECT product_id FROM search_results r
              WHERE r.query_id = q.query_id ORDER BY r.rank)) AS products_returned,
    (SELECT GROUP_CONCAT(rating, ', ')
       FROM search_feedback f WHERE f.query_id = q.query_id)  AS feedback
FROM search_queries q
ORDER BY q.query_id DESC
LIMIT 10;

-- name: Most frequent queries
SELECT
    LOWER(TRIM(query_text))   AS query,
    COUNT(*)                  AS searches,
    ROUND(AVG(latency_ms))    AS avg_latency_ms
FROM search_queries
GROUP BY LOWER(TRIM(query_text))
ORDER BY searches DESC, query
LIMIT 10;

-- name: Products returned most often
SELECT
    product_id,
    MAX(product_name)         AS product_name,
    COUNT(*)                  AS times_returned,
    ROUND(AVG(rank), 1)       AS avg_rank
FROM search_results
GROUP BY product_id
ORDER BY times_returned DESC, avg_rank
LIMIT 10;

-- name: Feedback summary
SELECT
    rating,
    COUNT(*)                                             AS responses,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1)   AS percent
FROM search_feedback
GROUP BY rating;

-- name: Queries to improve (marked not helpful)
SELECT
    q.query_text,
    f.product_id,
    f.comment,
    f.created_at
FROM search_feedback f
JOIN search_queries q ON q.query_id = f.query_id
WHERE f.rating = 'not_helpful'
ORDER BY f.feedback_id DESC
LIMIT 10;
