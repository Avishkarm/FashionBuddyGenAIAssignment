
-- =====================================================
-- TASK 2: PRODUCT CATALOG SQL PROFILING
-- FashionBuddy GenAI Assignment
-- Database: DuckDB
-- Source: data/product_catalog.csv
-- =====================================================

-- 1. Load product catalog into a SQL view

CREATE OR REPLACE VIEW product_catalog AS
SELECT *
FROM read_csv_auto(
    'data/product_catalog.csv',
    header = true,
    all_varchar = true
);


-- 2. Total product count

SELECT
    COUNT(*) AS total_products
FROM product_catalog;


-- 3. Product count by category

SELECT
    category,
    COUNT(*) AS product_count
FROM product_catalog
GROUP BY category
ORDER BY product_count DESC;


-- 4. Product count by brand

SELECT
    brand,
    COUNT(*) AS product_count
FROM product_catalog
GROUP BY brand
ORDER BY product_count DESC;


-- 5. Average price by category

SELECT
    category,
    ROUND(
        AVG(TRY_CAST(NULLIF(TRIM(price), '') AS DOUBLE)), 2
    ) AS average_price
FROM product_catalog
GROUP BY category
ORDER BY category;


-- 6. Missing data analysis
-- Checks NULL values and empty strings

SELECT 'product_id' AS column_name,
       COUNT(*) FILTER (
           WHERE product_id IS NULL OR TRIM(product_id) = ''
       ) AS missing_records
FROM product_catalog

UNION ALL

SELECT 'name',
       COUNT(*) FILTER (
           WHERE name IS NULL OR TRIM(name) = ''
       )
FROM product_catalog

UNION ALL

SELECT 'description',
       COUNT(*) FILTER (
           WHERE description IS NULL OR TRIM(description) = ''
       )
FROM product_catalog

UNION ALL

SELECT 'brand',
       COUNT(*) FILTER (
           WHERE brand IS NULL OR TRIM(brand) = ''
       )
FROM product_catalog

UNION ALL

SELECT 'category',
       COUNT(*) FILTER (
           WHERE category IS NULL OR TRIM(category) = ''
       )
FROM product_catalog

UNION ALL

SELECT 'price',
       COUNT(*) FILTER (
           WHERE price IS NULL OR TRIM(price) = ''
       )
FROM product_catalog

UNION ALL

SELECT 'product_url',
       COUNT(*) FILTER (
           WHERE product_url IS NULL OR TRIM(product_url) = ''
       )
FROM product_catalog;


-- 7. Identify duplicate product IDs

SELECT
    product_id,
    COUNT(*) AS duplicate_count
FROM product_catalog
WHERE product_id IS NOT NULL
  AND TRIM(product_id) <> ''
GROUP BY product_id
HAVING COUNT(*) > 1;


-- 8. Identify invalid prices
-- Invalid if non-numeric or negative

SELECT
    product_id,
    name,
    price
FROM product_catalog
WHERE price IS NOT NULL
  AND TRIM(price) <> ''
  AND (
      TRY_CAST(price AS DOUBLE) IS NULL
      OR TRY_CAST(price AS DOUBLE) < 0
  );


-- 9. Identify invalid product URLs

SELECT
    product_id,
    product_url
FROM product_catalog
WHERE product_url IS NOT NULL
  AND TRIM(product_url) <> ''
  AND NOT REGEXP_MATCHES(
      TRIM(product_url),
      '^https?://[^[:space:]]+$'
  );


-- 10. Identify incomplete product records

SELECT
    product_id,
    name,
    brand,
    category,
    description,
    price
FROM product_catalog
WHERE product_id IS NULL OR TRIM(product_id) = ''
   OR name IS NULL OR TRIM(name) = ''
   OR brand IS NULL OR TRIM(brand) = ''
   OR category IS NULL OR TRIM(category) = ''
   OR description IS NULL OR TRIM(description) = ''
   OR price IS NULL OR TRIM(price) = '';


-- 11. Missing business-critical attributes

SELECT
    'product_id' AS attribute,
    COUNT(*) FILTER (
        WHERE product_id IS NULL OR TRIM(product_id) = ''
    ) AS missing_records,
    'Required for product identification' AS business_impact
FROM product_catalog

UNION ALL

SELECT
    'name',
    COUNT(*) FILTER (
        WHERE name IS NULL OR TRIM(name) = ''
    ),
    'Required for product identification and display'
FROM product_catalog

UNION ALL

SELECT
    'brand',
    COUNT(*) FILTER (
        WHERE brand IS NULL OR TRIM(brand) = ''
    ),
    'Important for brand-based recommendations'
FROM product_catalog

UNION ALL

SELECT
    'category',
    COUNT(*) FILTER (
        WHERE category IS NULL OR TRIM(category) = ''
    ),
    'Important for category-based recommendations'
FROM product_catalog

UNION ALL

SELECT
    'description',
    COUNT(*) FILTER (
        WHERE description IS NULL OR TRIM(description) = ''
    ),
    'Important for semantic search and embeddings'
FROM product_catalog

UNION ALL

SELECT
    'price',
    COUNT(*) FILTER (
        WHERE price IS NULL OR TRIM(price) = ''
    ),
    'Important for price-based filtering'
FROM product_catalog;


-- 12. Fields that may degrade recommendation quality

SELECT
    product_id,
    name,
    CASE
        WHEN description IS NULL OR TRIM(description) = ''
            THEN 'Missing description: may reduce embedding quality'
        WHEN brand IS NULL OR TRIM(brand) = ''
            THEN 'Missing brand: may reduce brand relevance'
        WHEN category IS NULL OR TRIM(category) = ''
            THEN 'Missing category: may reduce category relevance'
        WHEN price IS NULL OR TRIM(price) = ''
            THEN 'Missing price: may affect price filtering'
    END AS recommendation_quality_issue
FROM product_catalog
WHERE description IS NULL OR TRIM(description) = ''
   OR brand IS NULL OR TRIM(brand) = ''
   OR category IS NULL OR TRIM(category) = ''
   OR price IS NULL OR TRIM(price) = '';
