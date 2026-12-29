import warnings
import os
import pandas as pd

from dotenv import load_dotenv
from astrapy import DataAPIClient

# Load .env from the same directory as this Python file
from pathlib import Path

env_path = Path(__file__).resolve().parent / ".env"

load_dotenv(dotenv_path=env_path, override=True)

print("ENV file exists:", env_path.exists())
print("Endpoint loaded:", bool(os.getenv("ASTRA_DB_API_ENDPOINT")))
print("Token loaded:", bool(os.getenv("ASTRA_DB_APPLICATION_TOKEN")))
# -------------------------------------------------------
# Configuration
# -------------------------------------------------------


COLLECTION_NAME = "product_catalogs"

KEYSPACE = "fashionbuddy"

VECTOR_DIMENSION = 384

# for initial testing

LIMIT_ROWS = 1000

# -------------------------------------------------------
# Astra Configuration
# -------------------------------------------------------

ASTRA_DB_API_ENDPOINT = os.getenv(
    "ASTRA_DB_API_ENDPOINT"
)

ASTRA_DB_APPLICATION_TOKEN = os.getenv(
    "ASTRA_DB_APPLICATION_TOKEN"
)

# -------------------------------------------------------
# Validate config
# -------------------------------------------------------

if not ASTRA_DB_API_ENDPOINT:
    raise ValueError(
        "ASTRA_DB_API_ENDPOINT missing"
    )

if not ASTRA_DB_APPLICATION_TOKEN:
    raise ValueError(
        "ASTRA_DB_APPLICATION_TOKEN missing"
    )



# -------------------------------------------------------
# Connect Astra
# -------------------------------------------------------

print("Connecting to Astra DB...")

client = DataAPIClient()

database = client.get_database(
    ASTRA_DB_API_ENDPOINT,
    token=ASTRA_DB_APPLICATION_TOKEN
)

print("Connected")

# -------------------------------------------------------
# Collection Exists?
# -------------------------------------------------------

try:

    collections = list(
        database.list_collection_names(
            keyspace=KEYSPACE
        )
    )

except Exception:

    collections = []

print(f"Collections: {collections}")


print("\nVector Database Connection verification Completed.")