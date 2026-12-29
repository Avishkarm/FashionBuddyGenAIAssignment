
-- ============================================================
-- TASK 2: PRODUCT CATALOG SQL PROFILING
-- Project: FashionBuddy GenAI
-- Database: SQLite
-- Table: product_catalog
-- ============================================================


-- 1. CREATE PRODUCT CATALOG TABLE
-- Import your CSV data into this table.
-- Map product_name from CSV to name in this table.

CREATE TABLE IF NOT EXISTS product_catalog (
    product_id TEXT,
    name TEXT,
    description TEXT,
    brand TEXT,
    category TEXT,
    price TEXT,
    product_url TEXT
);


-- ============================================================
-- 2. TOTAL PRODUCT COUNT
-- ============================================================

SELECT
    COUNT(*) AS total_products
FROM product_catalog;


-- ============================================================
-- 3. PRODUCT COUNT BY CATEGORY
-- ============================================================

SELECT
    category,
    COUNT(*) AS product_count
FROM product_catalog
WHERE category IS NOT NULL
  AND TRIM(category) <> ''
GROUP BY category
ORDER BY product_count DESC;


-- ============================================================
-- 4. PRODUCT COUNT BY BRAND
-- ============================================================

SELECT
    brand,
    COUNT(*) AS product_count
FROM product_catalog
WHERE brand IS NOT NULL
  AND TRIM(brand) <> ''
GROUP BY brand
ORDER BY product_count DESC;


-- ============================================================
-- 5. AVERAGE PRICE BY CATEGORY
-- ============================================================

SELECT
    category,
    ROUND(AVG(CAST(price AS REAL)), 2) AS average_price
FROM product_catalog
WHERE category IS NOT NULL
  AND TRIM(category) <> ''
  AND price IS NOT NULL
  AND TRIM(price) <> ''
  AND TRIM(price) NOT GLOB '*[^0-9.]*'
  AND CAST(price AS REAL) >= 0
GROUP BY category
ORDER BY average_price DESC;


-- ============================================================
-- 6. MISSING DATA ANALYSIS
-- Detect NULL values and empty strings
-- ============================================================

SELECT 'product_id' AS column_name,
       SUM(CASE WHEN product_id IS NULL
                 OR TRIM(product_id) = ''
                THEN 1 ELSE 0 END) AS missing_records
FROM product_catalog

UNION ALL

SELECT 'name',
       SUM(CASE WHEN name IS NULL
                 OR TRIM(name) = ''
                THEN 1 ELSE 0 END)
FROM product_catalog

UNION ALL

SELECT 'description',
       SUM(CASE WHEN description IS NULL
                 OR TRIM(description) = ''
                THEN 1 ELSE 0 END)
FROM product_catalog

UNION ALL

SELECT 'brand',
       SUM(CASE WHEN brand IS NULL
                 OR TRIM(brand) = ''
                THEN 1 ELSE 0 END)
FROM product_catalog

UNION ALL

SELECT 'category',
       SUM(CASE WHEN category IS NULL
                 OR TRIM(category) = ''
                THEN 1 ELSE 0 END)
FROM product_catalog

UNION ALL

SELECT 'price',
       SUM(CASE WHEN price IS NULL
                 OR TRIM(price) = ''
                THEN 1 ELSE 0 END)
FROM product_catalog

UNION ALL

SELECT 'product_url',
       SUM(CASE WHEN product_url IS NULL
                 OR TRIM(product_url) = ''
                THEN 1 ELSE 0 END)
FROM product_catalog;


-- ============================================================
-- 7. DETECT DUPLICATE PRODUCT IDS
-- ============================================================

SELECT
    product_id,
    COUNT(*) AS duplicate_count
FROM product_catalog
WHERE product_id IS NOT NULL
  AND TRIM(product_id) <> ''
GROUP BY product_id
HAVING COUNT(*) > 1;


-- ============================================================
-- 8. INVALID PRICE ANALYSIS
-- Identify non-numeric and negative prices
-- ============================================================

SELECT
    product_id,
    name,
    price
FROM product_catalog
WHERE price IS NOT NULL
  AND TRIM(price) <> ''
  AND (
      TRIM(price) GLOB '*[^0-9.]*'
      OR TRIM(price) NOT GLOB '*[0-9]*'
      OR CAST(price AS REAL) < 0
  );


-- ============================================================
-- 9. INVALID PRODUCT URL ANALYSIS
-- Basic HTTP/HTTPS format validation
-- ============================================================

SELECT
    product_id,
    name,
    product_url
FROM product_catalog
WHERE product_url IS NULL
   OR TRIM(product_url) = ''
   OR (
       LOWER(TRIM(product_url)) NOT LIKE 'http://%'
       AND LOWER(TRIM(product_url)) NOT LIKE 'https://%'
   )
   OR LOWER(TRIM(product_url)) NOT LIKE '%._%';


-- ============================================================
-- 10. INCOMPLETE PRODUCT RECORDS
-- Identify products missing important attributes
-- ============================================================

SELECT
    product_id,
    name,
    brand,
    category,
    price,
    description
FROM product_catalog
WHERE product_id IS NULL OR TRIM(product_id) = ''
   OR name IS NULL OR TRIM(name) = ''
   OR brand IS NULL OR TRIM(brand) = ''
   OR category IS NULL OR TRIM(category) = ''
   OR price IS NULL OR TRIM(price) = ''
   OR description IS NULL OR TRIM(description) = '';


-- ============================================================
-- 11. BUSINESS-CRITICAL ATTRIBUTE ANALYSIS
-- ============================================================

SELECT
    SUM(CASE WHEN brand IS NULL OR TRIM(brand) = ''
             THEN 1 ELSE 0 END) AS missing_brand,

    SUM(CASE WHEN category IS NULL OR TRIM(category) = ''
             THEN 1 ELSE 0 END) AS missing_category,

    SUM(CASE WHEN price IS NULL OR TRIM(price) = ''
             THEN 1 ELSE 0 END) AS missing_price,

    SUM(CASE WHEN description IS NULL OR TRIM(description) = ''
             THEN 1 ELSE 0 END) AS missing_description,

    SUM(CASE WHEN product_url IS NULL OR TRIM(product_url) = ''
             THEN 1 ELSE 0 END) AS missing_product_url

FROM product_catalog;


-- ============================================================
-- 12. FIELDS THAT MAY DEGRADE RECOMMENDATION QUALITY
-- ============================================================

SELECT
    'name' AS attribute,
    SUM(CASE WHEN name IS NULL OR TRIM(name) = ''
             THEN 1 ELSE 0 END) AS missing_records,
    'High impact: product identification' AS recommendation_impact
FROM product_catalog

UNION ALL

SELECT
    'brand',
    SUM(CASE WHEN brand IS NULL OR TRIM(brand) = ''
             THEN 1 ELSE 0 END),
    'High impact: brand-based recommendations'
FROM product_catalog

UNION ALL

SELECT
    'category',
    SUM(CASE WHEN category IS NULL OR TRIM(category) = ''
             THEN 1 ELSE 0 END),
    'High impact: category-based recommendations'
FROM product_catalog

UNION ALL

SELECT
    'description',
    SUM(CASE WHEN description IS NULL OR TRIM(description) = ''
             THEN 1 ELSE 0 END),
    'High impact: semantic search and embeddings'
FROM product_catalog

UNION ALL

SELECT
    'price',
    SUM(CASE WHEN price IS NULL OR TRIM(price) = ''
             THEN 1 ELSE 0 END),
    'Medium impact: price filtering and ranking'
FROM product_catalog;


-- ============================================================
-- END OF PRODUCT CATALOG PROFILING
-- ============================================================
