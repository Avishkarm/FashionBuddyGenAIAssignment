"""Checks for the data quality DAG, and the report it produces."""

import re
from collections import Counter
from datetime import datetime, timezone

from pipelines import config
from pipelines.catalog import (
    REQUIRED_COLUMNS, is_valid_url, parse_price, write_csv,
)

# Business rules: edit these when the catalog changes.
PRODUCT_ID_FORMAT = re.compile(r"P\d{5}")
PRICE_RANGE = (5, 500)
MIN_DESCRIPTION_LENGTH = 20
ALLOWED_CATEGORIES = {
    "blouse", "coat", "dress", "hoodie", "jacket", "jeans", "shirt",
    "shoes", "shorts", "skirt", "sweater", "t-shirt", "trousers",
}


def run_check(name, severity, rows, is_bad):
    """Run one check over all rows and list the products that fail it."""
    failed = [row["product_id"] or "(no id)" for row in rows if is_bad(row)]
    if not failed:
        status = "PASSED"
    else:
        status = "FAILED" if severity == "error" else "WARNING"
    return {"check": name, "severity": severity, "status": status, "failed": failed}


# ---------------------------------------------------
# Catalog validation: is the data complete and well formed?
# ---------------------------------------------------

def catalog_checks(rows):
    ids = Counter(row["product_id"] for row in rows)

    def bad_price(row):
        price = parse_price(row["price"])
        return bool(row["price"]) and (price is None or price < 0)

    checks = [
        run_check(f"Missing {column}", "error", rows, lambda r, c=column: not r[c])
        for column in REQUIRED_COLUMNS
    ]
    checks.append(run_check("Price is a valid number", "error", rows, bad_price))
    checks.append(run_check(
        "Duplicate product_id", "error", rows, lambda r: ids[r["product_id"]] > 1
    ))
    for column in ("image_url", "product_url"):
        checks.append(run_check(
            f"Valid {column}", "error", rows,
            lambda r, c=column: bool(r[c]) and not is_valid_url(r[c]),
        ))
    return checks


# ---------------------------------------------------
# Rule validation: does the data make business sense?
# ---------------------------------------------------

def rule_checks(rows):
    names = Counter(row["name"].lower() for row in rows)
    low, high = PRICE_RANGE

    def price_out_of_range(row):
        price = parse_price(row["price"])
        return price is not None and not low <= price <= high

    return [
        run_check("Product ID looks like P00001", "error", rows,
                  lambda r: not PRODUCT_ID_FORMAT.fullmatch(r["product_id"])),
        run_check("Category is in the allowed list", "error", rows,
                  lambda r: r["category"].lower() not in ALLOWED_CATEGORIES),
        run_check(f"Price is between {low} and {high}", "warning", rows,
                  price_out_of_range),
        run_check("Name contains the brand", "warning", rows,
                  lambda r: r["brand"].lower() not in r["name"].lower()),
        run_check("Description mentions the category", "warning", rows,
                  lambda r: r["category"].lower() not in r["description"].lower()),
        run_check(f"Description has {MIN_DESCRIPTION_LENGTH}+ characters", "warning",
                  rows, lambda r: len(r["description"]) < MIN_DESCRIPTION_LENGTH),
        run_check("URLs contain the product ID", "warning", rows,
                  lambda r: r["product_id"] not in r["product_url"]
                  or r["product_id"] not in r["image_url"]),
        run_check("Product name is unique", "warning", rows,
                  lambda r: names[r["name"].lower()] > 1),
    ]


# ---------------------------------------------------
# Report
# ---------------------------------------------------

def write_report(total_products, catalog_results, rule_results):
    """Write the summary (.md), check results (.csv) and failing products (.csv)."""
    results = (
        [{"stage": "Catalog", **check} for check in catalog_results]
        + [{"stage": "Rules", **check} for check in rule_results]
    )
    rows = [{**r, "failed_records": len(r["failed"])} for r in results]
    write_csv(
        config.REPORTS_DIR / "catalog_quality_report.csv",
        [{k: v for k, v in row.items() if k != "failed"} for row in rows],
        ["stage", "check", "severity", "status", "failed_records"],
    )
    write_csv(
        config.REPORTS_DIR / "catalog_quality_issues.csv",
        [
            {"product_id": product_id, "check": r["check"], "severity": r["severity"]}
            for r in results for product_id in r["failed"]
        ],
        ["product_id", "check", "severity"],
    )

    counts = Counter(r["status"] for r in results)
    generated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        "# Catalog data quality report",
        "",
        f"Generated {generated} from {total_products} products.",
        "",
        f"**{counts['PASSED']} passed, {counts['WARNING']} warnings, "
        f"{counts['FAILED']} failed**",
        "",
        "| Stage | Check | Status | Failed records |",
        "| --- | --- | --- | --- |",
    ]
    lines += [
        f"| {r['stage']} | {r['check']} | {r['status']} | {r['failed_records']} |"
        for r in rows
    ]
    path = config.REPORTS_DIR / "catalog_quality_summary.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return dict(counts)
