"""Settings for the Week 3 pipelines, read from the project's .env file."""

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

CATALOG_CSV = BASE_DIR / os.getenv("PRODUCT_CSV_FILE", "data/product_catalog.csv")
REPORTS_DIR = BASE_DIR / "Reports"
STAGING_DIR = BASE_DIR / "data" / "staging"
SEARCH_LOG_DB = BASE_DIR / "data" / "search_logs.db"

KEYSPACE = os.getenv("ASTRA_DB_KEYSPACE", "fashionbuddy")
COLLECTION = os.getenv("ASTRA_TARGET_COLLECTION", "product_catalogs")

# Products and search queries must be embedded with the same model,
# otherwise the similarity scores are meaningless.
MODEL_NAME = os.getenv("HF_MODEL_NAME", "sentence-transformers/all-MiniLM-L6-v2")
DEVICE = os.getenv("HF_DEVICE", "cpu")
BATCH_SIZE = int(os.getenv("EMBEDDING_BATCH_SIZE", "32"))


def astra_credentials():
    """Return (endpoint, token), or fail with a clear message."""
    endpoint = os.getenv("ASTRA_DB_API_ENDPOINT")
    token = os.getenv("ASTRA_DB_APPLICATION_TOKEN")
    if not endpoint or not token:
        raise ValueError(
            "ASTRA_DB_API_ENDPOINT and ASTRA_DB_APPLICATION_TOKEN must be set in .env"
        )
    return endpoint, token
