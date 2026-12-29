"""TASK-1: Catalog Ingestion DAG

Read Catalog -> Validate Data -> Generate Embeddings -> Load Astra DB
"""

import sys
from datetime import datetime, timedelta
from pathlib import Path

from airflow.sdk import dag, task

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pipelines import astra_store, catalog, config, embedder  # noqa: E402

# Stop the load if more than this share of the catalog is invalid.
MAX_REJECTED_SHARE = 0.10


@dag(
    dag_id="catalog_ingestion",
    description="Load the full product catalog into Astra DB",
    schedule=None,  # full load, run on demand; embedding_refresh keeps it current
    start_date=datetime(2026, 1, 1),
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 2, "retry_delay": timedelta(minutes=1)},
    tags=["fashionbuddy", "week3"],
)
def catalog_ingestion():

    @task
    def read_catalog(run_id=None):
        rows = catalog.read_catalog()
        print(f"Read {len(rows)} products from {config.CATALOG_CSV.name}")
        return catalog.write_staging(run_id, "raw", rows)

    @task
    def validate_data(raw_path, run_id=None):
        rows = catalog.read_staging(raw_path)
        valid, rejected = catalog.split_valid(rows)
        print(f"{len(valid)} valid, {len(rejected)} rejected")

        report = config.REPORTS_DIR / "rejected_products.csv"
        catalog.write_csv(report, rejected, catalog.REQUIRED_COLUMNS + ["reasons"])

        if not valid:
            raise ValueError("The catalog has no valid products")
        if len(rejected) > MAX_REJECTED_SHARE * len(rows):
            raise ValueError(f"Too many invalid products, see {report}")
        return catalog.write_staging(run_id, "valid", valid)

    @task
    def generate_embeddings(valid_path, run_id=None):
        rows = [catalog.add_hashes(row) for row in catalog.read_staging(valid_path)]
        vectors = embedder.embed([row["embedding_text"] for row in rows])
        for row, vector in zip(rows, vectors):
            row["vector"] = vector
        print(f"Generated {len(rows)} vectors of {len(vectors[0])} dimensions")
        return catalog.write_staging(run_id, "embedded", rows)

    @task
    def load_astra_db(embedded_path, run_id=None):
        loaded = astra_store.upsert_products(catalog.read_staging(embedded_path))
        print(f"Loaded {loaded} products into {config.KEYSPACE}.{config.COLLECTION}")
        catalog.clear_staging(run_id)
        return loaded

    load_astra_db(generate_embeddings(validate_data(read_catalog())))


catalog_ingestion()
