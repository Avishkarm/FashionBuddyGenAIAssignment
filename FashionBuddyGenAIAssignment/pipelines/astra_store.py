"""Read from and write to the Astra DB product collection."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

from pipelines import config
from pipelines.catalog import parse_price

WRITE_THREADS = 8


# ---------------------------------------------------
# Connection
# ---------------------------------------------------

def get_database():
    from astrapy import DataAPIClient

    endpoint, token = config.astra_credentials()
    return DataAPIClient().get_database(
        endpoint, token=token, keyspace=config.KEYSPACE
    )


def get_collection(dimension=None):
    """Return the collection, or None if it does not exist.

    Pass a vector dimension to create the collection when it is missing.
    """
    database = get_database()
    if config.COLLECTION in database.list_collection_names():
        return database.get_collection(config.COLLECTION)
    if dimension is None:
        return None

    from astrapy.constants import VectorMetric
    from astrapy.info import CollectionDefinition

    definition = (
        CollectionDefinition.builder()
        .with_vector_dimension(dimension)
        .with_vector_metric(VectorMetric.COSINE)
        .build()
    )
    return database.create_collection(config.COLLECTION, definition=definition)


# ---------------------------------------------------
# Reads
# ---------------------------------------------------

def stored_state():
    """Return {product_id: hashes and model} for every stored product."""
    collection = get_collection()
    if collection is None:
        return {}
    fields = {"description_hash": True, "metadata_hash": True, "embedding_model": True}
    return {doc["_id"]: doc for doc in collection.find({}, projection=fields)}


def similar_products(vector, limit):
    """Return the products closest to the vector, best match first."""
    collection = get_collection()
    if collection is None:
        raise RuntimeError(
            f"Collection '{config.COLLECTION}' not found in keyspace "
            f"'{config.KEYSPACE}'. Run the catalog_ingestion DAG first."
        )
    return list(collection.find(
        {},
        sort={"$vector": vector},
        limit=limit,
        projection={"name": True, "brand": True, "category": True, "price": True},
        include_similarity=True,
    ))


# ---------------------------------------------------
# Writes
# ---------------------------------------------------

def _now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _metadata(row):
    return {
        "price": parse_price(row["price"]),
        "image_url": row["image_url"],
        "product_url": row["product_url"],
        "metadata_hash": row["metadata_hash"],
    }


def _run_all(function, rows):
    with ThreadPoolExecutor(WRITE_THREADS) as pool:
        # list() re-raises any error, so a failed write fails the Airflow task.
        return len(list(pool.map(function, rows)))


def upsert_products(rows):
    """Insert or replace products that carry a new vector. Returns the count.

    Replacing by _id makes a retry safe: it never creates duplicates.
    """
    if not rows:
        return 0
    collection = get_collection(dimension=len(rows[0]["vector"]))

    def upsert(row):
        document = {
            "_id": row["product_id"],
            "product_id": row["product_id"],
            "name": row["name"],
            "product_name": row["name"],  # field used by embedding_refresh.py
            "category": row["category"],
            "brand": row["brand"],
            "description": row["description"],
            **_metadata(row),
            "embedding_text": row["embedding_text"],
            "description_hash": row["description_hash"],
            "embedding_model": config.MODEL_NAME,
            "embedding_updated_at": _now(),
            "$vector": row["vector"],
        }
        collection.replace_one({"_id": document["_id"]}, document, upsert=True)

    return _run_all(upsert, rows)


def update_metadata(rows):
    """Update price and URLs only, keeping the stored vector. Returns the count."""
    if not rows:
        return 0
    collection = get_collection()

    def update(row):
        collection.update_one({"_id": row["product_id"]}, {"$set": _metadata(row)})

    return _run_all(update, rows)
