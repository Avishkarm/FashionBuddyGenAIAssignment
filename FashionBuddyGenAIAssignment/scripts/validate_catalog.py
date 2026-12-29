
import os
import re
import pandas as pd
from urllib.parse import urlparse

# ==========================================
# CONFIGURATION
# ==========================================

CSV_FILE = "data/product_catalog.csv"
REPORT_FILE = "reports/data_quality_report.csv"

# Mandatory fields
REQUIRED_COLUMNS = [
    "product_id",
    "product_name",
    "category",
    "price",
    "description",
    "product_url"
]

# Expected numeric fields
NUMERIC_COLUMNS = ["price"]

# Expected text fields
TEXT_COLUMNS = [
    "product_name",
    "category",
    "description"
]


# ==========================================
# URL VALIDATION
# ==========================================

def is_valid_url(url):
    """Check whether a URL has a valid HTTP/HTTPS format."""

    if pd.isna(url) or str(url).strip() == "":
        return False

    try:
        parsed = urlparse(str(url).strip())

        return (
            parsed.scheme in ["http", "https"]
            and bool(parsed.netloc)
            and "." in parsed.netloc
        )

    except Exception:
        return False


# ==========================================
# MAIN VALIDATION PIPELINE
# ==========================================

def validate_catalog():

    print("\n========== PRODUCT CATALOG VALIDATION ==========\n")

    # Check input file
    if not os.path.exists(CSV_FILE):
        print(f"ERROR: Input file not found: {CSV_FILE}")
        return

    # Load CSV
    df = pd.read_csv(CSV_FILE)
    df.rename(columns={
        "name": "product_name"
    }, inplace=True)
    print(f"Total products loaded: {len(df)}")

    report = []

    def add_result(check, status, failed_count, details):
        report.append({
            "Validation_Check": check,
            "Status": status,
            "Failed_Records": failed_count,
            "Details": details
        })

    # ==========================================
    # 1. CHECK MANDATORY COLUMNS
    # ==========================================

    missing_columns = [
        col for col in REQUIRED_COLUMNS
        if col not in df.columns
    ]

    if missing_columns:
        add_result(
            "Mandatory Columns",
            "FAILED",
            len(missing_columns),
            f"Missing columns: {', '.join(missing_columns)}"
        )
    else:
        add_result(
            "Mandatory Columns",
            "PASSED",
            0,
            "All mandatory columns are present."
        )

    # ==========================================
    # 2. CHECK MISSING VALUES
    # ==========================================

    available_required = [
        col for col in REQUIRED_COLUMNS
        if col in df.columns
    ]

    missing_value_count = 0

    for col in available_required:

        missing = df[col].isna() | (
            df[col].astype(str).str.strip() == ""
        )

        count = int(missing.sum())
        missing_value_count += count

        add_result(
            f"Missing Values - {col}",
            "PASSED" if count == 0 else "FAILED",
            count,
            f"{count} missing values in {col}."
        )

    # ==========================================
    # 3. VALIDATE DATA TYPES
    # ==========================================

    for col in NUMERIC_COLUMNS:

        if col not in df.columns:
            continue

        converted = pd.to_numeric(df[col], errors="coerce")

        invalid = (
            (df[col].notna())
            & (df[col].astype(str).str.strip() != "")
            & (converted.isna() | ~converted.map(
                lambda x: pd.isna(x) or float("-inf") < x < float("inf")
            ))
        )

        # Prices should not be negative
        if col == "price":
            invalid |= converted < 0

        count = int(invalid.sum())

        add_result(
            f"Data Type - {col}",
            "PASSED" if count == 0 else "FAILED",
            count,
            f"{count} invalid numeric values in {col}."
        )

    for col in TEXT_COLUMNS:

        if col not in df.columns:
            continue

        invalid = df[col].notna() & ~df[col].map(
            lambda x: isinstance(x, str)
        )

        count = int(invalid.sum())

        add_result(
            f"Data Type - {col}",
            "PASSED" if count == 0 else "FAILED",
            count,
            f"{count} invalid text values in {col}."
        )

    # ==========================================
    # 4. DUPLICATE PRODUCT IDs
    # ==========================================

    if "product_id" in df.columns:

        duplicate_mask = (
            df["product_id"].notna()
            & df["product_id"].astype(str).str.strip().ne("")
            & df["product_id"].duplicated(keep=False)
        )

        duplicate_count = int(duplicate_mask.sum())

        add_result(
            "Duplicate Product IDs",
            "PASSED" if duplicate_count == 0 else "FAILED",
            duplicate_count,
            f"{duplicate_count} rows have duplicate product IDs."
        )

    # ==========================================
    # 5. VALIDATE PRODUCT URLS
    # ==========================================

    if "product_url" in df.columns:

        invalid_urls = ~df["product_url"].apply(is_valid_url)

        invalid_url_count = int(invalid_urls.sum())

        add_result(
            "URL Validation",
            "PASSED" if invalid_url_count == 0 else "FAILED",
            invalid_url_count,
            f"{invalid_url_count} invalid product URLs."
        )

    # ==========================================
    # 6. GENERATE DATA QUALITY REPORT
    # ==========================================

    os.makedirs("reports", exist_ok=True)

    report_df = pd.DataFrame(report)

    report_df.to_csv(REPORT_FILE, index=False)

    # ==========================================
    # 7. DISPLAY SUMMARY
    # ==========================================

    total_checks = len(report_df)
    passed = int((report_df["Status"] == "PASSED").sum())
    failed = int((report_df["Status"] == "FAILED").sum())

    print("\n========== VALIDATION SUMMARY ==========")

    print(f"Total records: {len(df)}")
    print(f"Total validation checks: {total_checks}")
    print(f"Passed checks: {passed}")
    print(f"Failed checks: {failed}")

    print("\n========== VALIDATION DETAILS ==========\n")

    print(report_df.to_string(index=False))

    print(f"\nData quality report saved to: {REPORT_FILE}")

    if failed == 0:
        print("\nSUCCESS: Product catalog passed all validation checks!")
    else:
        print("\nWARNING: Data quality issues detected. Please review the report.")

    print("\n========================================\n")


# ==========================================
# EXECUTION
# ==========================================

if __name__ == "__main__":
    validate_catalog()
