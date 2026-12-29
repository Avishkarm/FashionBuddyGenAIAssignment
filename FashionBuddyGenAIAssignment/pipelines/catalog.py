"""Read, clean and validate the product catalog, and hash it for change detection."""

import csv
import hashlib
import json
import math
import re
import shutil
import unicodedata
from html import unescape
from urllib.parse import urlparse

from pipelines import config

REQUIRED_COLUMNS = [
    "product_id", "name", "category", "brand",
    "description", "price", "image_url", "product_url",
]


# ---------------------------------------------------
# Reading and cleaning
# ---------------------------------------------------

def clean_text(value):
    """Strip HTML and control characters, and normalize Unicode and whitespace."""
    text = unescape(str(value or ""))
    text = re.sub(r"<[^>]+>", " ", text)
    text = unicodedata.normalize("NFKC", text)
    text = re.sub(r"[\x00-\x1f\x7f]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def read_catalog(path=None):
    """Return the catalog as a list of cleaned dicts (all values are strings)."""
    path = path or config.CATALOG_CSV
    with open(path, encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        missing = [c for c in REQUIRED_COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"{path} is missing columns: {', '.join(missing)}")
        return [{c: clean_text(row[c]) for c in REQUIRED_COLUMNS} for row in reader]


# ---------------------------------------------------
# Validation
# ---------------------------------------------------

def parse_price(value):
    """Return the price as a float, or None if it is not a finite number."""
    try:
        price = float(value)
    except (TypeError, ValueError):
        return None
    return price if math.isfinite(price) else None


def is_valid_url(url):
    try:
        parsed = urlparse(url)
    except ValueError:
        return False
    return parsed.scheme in ("http", "https") and "." in parsed.netloc


def row_errors(row):
    """Return the reasons this row cannot be loaded (empty list = valid)."""
    errors = [f"missing {c}" for c in REQUIRED_COLUMNS if not row[c]]
    if row["price"]:
        price = parse_price(row["price"])
        if price is None:
            errors.append("price is not a number")
        elif price < 0:
            errors.append("price is negative")
    for column in ("image_url", "product_url"):
        if row[column] and not is_valid_url(row[column]):
            errors.append(f"invalid {column}")
    return errors


def split_valid(rows):
    """Split rows into (valid, rejected). A repeated product_id keeps its first row."""
    valid, rejected, seen = [], [], set()
    for row in rows:
        errors = row_errors(row)
        if row["product_id"] and row["product_id"] in seen:
            errors.append("duplicate product_id")
        if errors:
            rejected.append({**row, "reasons": "; ".join(errors)})
        else:
            seen.add(row["product_id"])
            valid.append(row)
    return valid, rejected


# ---------------------------------------------------
# Embedding text and hashes
# ---------------------------------------------------

def sha256(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def add_hashes(row):
    """Add the text to embed plus the two hashes that detect changes.

    description_hash uses the same text layout as scripts/embedding_refresh.py.
    metadata_hash covers fields that can change without needing a new embedding.
    """
    text = "\n".join([
        f"Product: {row['name']}",
        f"Brand: {row['brand']}",
        f"Category: {row['category']}",
        f"Description: {row['description']}",
    ])
    metadata = json.dumps(
        [parse_price(row["price"]), row["image_url"], row["product_url"]]
    )
    return {
        **row,
        "embedding_text": text,
        "description_hash": sha256(text),
        "metadata_hash": sha256(metadata),
    }


# ---------------------------------------------------
# Files passed between Airflow tasks
# ---------------------------------------------------
# XCom is meant for small values, so tasks write rows to a
# staging file and pass only the file's path to the next task.

def staging_dir(run_id):
    return config.STAGING_DIR / re.sub(r"[^A-Za-z0-9_-]", "_", run_id)


def write_staging(run_id, name, rows):
    folder = staging_dir(run_id)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{name}.jsonl"
    with open(path, "w", encoding="utf-8") as file:
        for row in rows:
            file.write(json.dumps(row, ensure_ascii=False) + "\n")
    return str(path)


def read_staging(path):
    with open(path, encoding="utf-8") as file:
        return [json.loads(line) for line in file]


def clear_staging(run_id):
    shutil.rmtree(staging_dir(run_id), ignore_errors=True)


def write_csv(path, rows, columns):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)
