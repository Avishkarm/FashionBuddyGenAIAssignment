"""TASK-2: Embedding Refresh DAG

Detect Changes -> Regenerate Embeddings -> Update Astra DB

Only products that are new or changed are embedded again.
"""

import sys
from datetime import datetime, timedelta
from pathlib import Path

from airflow.sdk import dag, task

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pipelines import astra_store, catalog, config, embedder  # noqa: E402


@dag(
    dag_id="embedding_refresh",
    description="Re-embed only the products that changed",
    schedule="@daily",
    start_date=datetime(2026, 1, 1),
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 2, "retry_delay": timedelta(minutes=1)},
    tags=["fashionbuddy", "week3"],
)
def embedding_refresh():

    @task
    def detect_changes(run_id=None):
        valid, rejected = catalog.split_valid(catalog.read_catalog())
        stored = astra_store.stored_state()
        changes = []
        counts = {"new": 0, "changed": 0, "metadata": 0, "unchanged": 0}

        for row in map(catalog.add_hashes, valid):
            old = stored.get(row["product_id"])
            if old is None:
                change = "new"
            elif (
                old.get("description_hash") != row["description_hash"]
                or old.get("embedding_model") != config.MODEL_NAME
            ):
                change = "changed"
            elif old.get("metadata_hash") != row["metadata_hash"]:
                change = "metadata"  # e.g. a new price: the vector is still right
            else:
                change = "unchanged"
            counts[change] += 1
            if change != "unchanged":
                changes.append({**row, "change": change})

        # Reported only. Deleting from Astra is left as a manual decision.
        in_csv = {row["product_id"] for row in valid + rejected}
        print(f"Changes: {counts}")
        print(f"Skipped as invalid: {len(rejected)}")
        print(f"In Astra but not in the catalog: {len(set(stored) - in_csv)}")
        return catalog.write_staging(run_id, "changes", changes)

    @task
    def regenerate_embeddings(changes_path, run_id=None):
        rows = catalog.read_staging(changes_path)
        to_embed = [row for row in rows if row["change"] in ("new", "changed")]
        if to_embed:
            vectors = embedder.embed([row["embedding_text"] for row in to_embed])
            for row, vector in zip(to_embed, vectors):
                row["vector"] = vector
        print(f"Regenerated {len(to_embed)} embeddings")
        return catalog.write_staging(run_id, "refreshed", rows)

    @task
    def update_astra_db(refreshed_path, run_id=None):
        rows = catalog.read_staging(refreshed_path)
        result = {
            "embeddings_updated": astra_store.upsert_products(
                [row for row in rows if "vector" in row]
            ),
            "metadata_updated": astra_store.update_metadata(
                [row for row in rows if "vector" not in row]
            ),
        }
        print(result)
        catalog.clear_staging(run_id)
        return result

    update_astra_db(regenerate_embeddings(detect_changes()))


embedding_refresh()
