
"""
TASK-5: Product Feature Engineering using PySpark

Objectives:
1. Extract Color from product description.
2. Extract Material from product description.
3. Extract Style from product description.
4. Extract Category from product description.
5. Generate enriched_product_catalog.

Input:
    data/product_catalog.csv

Output:
    data/enriched_product_catalog/
"""

import argparse
import re
import csv
from pathlib import Path

from pyspark.sql import SparkSession
from pyspark.sql.functions import col, udf, coalesce
from pyspark.sql.types import StringType
import os
import sys

# Tell PySpark to use the current Python interpreter
os.environ["PYSPARK_PYTHON"] = sys.executable
os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable

# ============================================================
# 1. CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent

INPUT_FILE = BASE_DIR / os.getenv(
    "PRODUCT_CSV_FILE",
    "data/product_catalog.csv"
)

OUTPUT_DIR = BASE_DIR / "data" / "enriched_product_catalog"


# ============================================================
# 2. FEATURE KEYWORDS
# ============================================================

COLOR_TERMS = [
    "black", "white", "red", "blue", "navy",
    "green", "olive", "yellow", "orange", "pink",
    "purple", "violet", "brown", "beige", "cream",
    "ivory", "grey", "gray", "charcoal", "maroon",
    "burgundy", "teal", "turquoise", "gold", "silver",
    "multicolor", "multicolour"
]

MATERIAL_TERMS = [
    "faux leather", "cotton", "polyester", "linen",
    "silk", "wool", "denim", "leather", "suede",
    "nylon", "rayon", "viscose", "acrylic",
    "spandex", "elastane", "cashmere", "velvet",
    "satin", "chiffon", "lace", "jersey", "knit",
    "canvas", "corduroy", "hemp", "jute"
]

STYLE_TERMS = [
    "party wear", "partywear", "streetwear",
    "street wear", "regular fit", "slim fit",
    "skinny fit", "relaxed fit", "a-line",
    "casual", "formal", "ethnic", "traditional",
    "western", "bohemian", "boho", "vintage",
    "classic", "modern", "minimalist", "sporty",
    "oversized", "floral", "striped", "checked",
    "checkered", "printed", "solid", "embroidered"
]

CATEGORY_TERMS = [
    "t-shirt", "t shirt", "shirt", "top",
    "blouse", "kurta", "kurti", "dress",
    "jeans", "trousers", "pants", "shorts",
    "skirt", "jacket", "coat", "sweater",
    "hoodie", "sweatshirt", "saree", "sari",
    "leggings", "jumpsuit", "romper", "suit",
    "blazer", "sandal", "sneaker", "shoe",
    "boot", "heel", "handbag", "backpack",
    "scarf"
]


# ============================================================
# 3. COMPILE KEYWORD PATTERNS
# ============================================================

def compile_terms(terms):

    terms = sorted(
        {term.strip().lower() for term in terms},
        key=len,
        reverse=True
    )

    pattern = (
        r"(?<![a-z0-9])("
        + "|".join(re.escape(term) for term in terms)
        + r")(?![a-z0-9])"
    )

    return re.compile(pattern, re.IGNORECASE)


COLOR_PATTERN = compile_terms(COLOR_TERMS)
MATERIAL_PATTERN = compile_terms(MATERIAL_TERMS)
STYLE_PATTERN = compile_terms(STYLE_TERMS)
CATEGORY_PATTERN = compile_terms(CATEGORY_TERMS)


# ============================================================
# 4. FEATURE EXTRACTION FUNCTIONS
# ============================================================

def extract_feature(description, pattern):

    if description is None:
        return None

    match = pattern.search(str(description).lower())

    if match:
        return match.group(1).strip().title()

    return None


def extract_color(description):
    return extract_feature(description, COLOR_PATTERN)


def extract_material(description):
    return extract_feature(description, MATERIAL_PATTERN)


def extract_style(description):
    return extract_feature(description, STYLE_PATTERN)


def extract_category(description):
    return extract_feature(description, CATEGORY_PATTERN)


# ============================================================
# 5. CREATE PYSPARK UDFS
# ============================================================

color_udf = udf(extract_color, StringType())

material_udf = udf(extract_material, StringType())

style_udf = udf(extract_style, StringType())

category_udf = udf(extract_category, StringType())


# ============================================================
# 6. MAIN FEATURE ENGINEERING PIPELINE
# ============================================================

def main():

    parser = argparse.ArgumentParser(
        description="TASK-5 Product Feature Engineering"
    )

    parser.add_argument(
        "--input",
        default=str(INPUT_FILE),
        help="Input product catalog CSV"
    )

    parser.add_argument(
        "--output",
        default=str(OUTPUT_DIR),
        help="Output enriched dataset directory"
    )

    args = parser.parse_args()

    input_path = Path(args.input)

    output_path = Path(args.output)

    if not input_path.is_absolute():
        input_path = BASE_DIR / input_path

    if not output_path.is_absolute():
        output_path = BASE_DIR / output_path

    if not input_path.exists():
        raise FileNotFoundError(
            f"Product CSV not found: {input_path}"
        )

    # --------------------------------------------------------
    # 6.1 START SPARK SESSION
    # --------------------------------------------------------

    spark = (
        SparkSession.builder
        .appName("FashionBuddy-FeatureEngineering")
        .getOrCreate()
    )

    spark.sparkContext.setLogLevel("WARN")

    try:

        # ----------------------------------------------------
        # 6.2 READ PRODUCT CATALOG
        # ----------------------------------------------------

        print("\nReading Product Catalog...")

        products = (
            spark.read
            .option("header", True)
            .option("inferSchema", True)
            .option("multiLine", True)
            .option("escape", '"')
            .csv(str(input_path))
        )

        print("\nOriginal Product Schema:")

        products.printSchema()

        if "description" not in products.columns:

            raise ValueError(
                "The CSV must contain a description column."
            )

        # ----------------------------------------------------
        # 6.3 EXTRACT PRODUCT FEATURES
        # ----------------------------------------------------

        print("\nExtracting product features...")

        enriched = (
            products

            .withColumn(
                "color",
                color_udf(col("description"))
            )

            .withColumn(
                "material",
                material_udf(col("description"))
            )

            .withColumn(
                "style",
                style_udf(col("description"))
            )

            .withColumn(
                "category_extracted",
                category_udf(col("description"))
            )
        )

        # ----------------------------------------------------
        # 6.4 STANDARDIZE CATEGORY
        # ----------------------------------------------------

        # Preserve existing category values.
        # Use extracted category if the original is null.

        if "category" in enriched.columns:

            enriched = enriched.withColumn(
                "category",
                coalesce(
                    col("category").cast("string"),
                    col("category_extracted")
                )
            )

        else:

            enriched = enriched.withColumn(
                "category",
                col("category_extracted")
            )

        # ----------------------------------------------------
        # 6.5 DISPLAY ENRICHED DATA
        # ----------------------------------------------------

        print("\nEnriched Product Schema:")

        enriched.printSchema()

        print("\nSample Enriched Products:")

        preview_columns = [
            column
            for column in [
                "product_id",
                "name",
                "description",
                "color",
                "material",
                "style",
                "category"
            ]
            if column in enriched.columns
        ]

        enriched.select(
            *preview_columns
        ).show(10, truncate=False)

        # ----------------------------------------------------
        # 6.6 FEATURE EXTRACTION STATISTICS
        # ----------------------------------------------------

        total_products = enriched.count()

        print("\nFEATURE EXTRACTION SUMMARY")

        print("--------------------------")

        print(
            "Total Products:",
            total_products
        )

        for feature in [
            "color",
            "material",
            "style",
            "category"
        ]:

            extracted_count = enriched.filter(
                col(feature).isNotNull()
                & (col(feature) != "")
            ).count()
            print(
                f"{feature}: "
                f"{extracted_count}/{total_products}"
            )
        # ----------------------------------------------------
        # 6.7 WRITE ENRICHED DATASET
        # ----------------------------------------------------
        print("\nSaving enriched product catalog...")

        output_file = output_path.with_suffix(".csv")

        # Collect the enriched data and save using Python's CSV writer
        rows = enriched.collect()

        with open(output_file, "w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(
                file,
                fieldnames=enriched.columns
            )
            writer.writeheader()

            for row in rows:
                writer.writerow(row.asDict())

        print(f"Successfully saved {len(rows)} products.")
        print(f"Output file: {output_file}")
        print("\n====================================")
        print(
            "SUCCESS: enriched_product_catalog created!"
        )
        print(
            "Output location:",
            output_path
        )
        print("Output format: CSV")
        print("====================================")
    finally:
        spark.stop()

# ============================================================
# 7. EXECUTION
# ============================================================
if __name__ == "__main__":
    main()
