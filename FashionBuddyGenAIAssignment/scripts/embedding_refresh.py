
import os
import re
import csv
import time
import hashlib
import logging
import argparse
import unicodedata

from html import unescape
from pathlib import Path
from astrapy.constants import VectorMetric
from astrapy.info import CollectionDefinition
from dotenv import load_dotenv
from astrapy import DataAPIClient
from sentence_transformers import SentenceTransformer


# ==================================================
# 1. CONFIGURATION
# ==================================================

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

CSV_FILE = BASE_DIR / os.getenv(
    "PRODUCT_CSV_FILE", "product_catalog.csv"
)

ASTRA_ENDPOINT = os.getenv("ASTRA_DB_API_ENDPOINT")
ASTRA_TOKEN = os.getenv("ASTRA_DB_APPLICATION_TOKEN")

TARGET_COLLECTION = os.getenv(
    "ASTRA_TARGET_COLLECTION", "product_catalogs"
)

MODEL_NAME = os.getenv(
    "HF_MODEL_NAME",
    "sentence-transformers/all-MiniLM-L6-v2"
)

DEVICE = os.getenv("HF_DEVICE", "cpu")

BATCH_SIZE = int(os.getenv("EMBEDDING_BATCH_SIZE", "32"))

# CSV column mappings (override these in .env if needed)
ID_FIELD = os.getenv("CSV_ID_FIELD", "product_id")
NAME_FIELD = os.getenv("CSV_NAME_FIELD", "product_name")
DESCRIPTION_FIELD = os.getenv("CSV_DESCRIPTION_FIELD", "description")
BRAND_FIELD = os.getenv("CSV_BRAND_FIELD", "brand")
CATEGORY_FIELD = os.getenv("CSV_CATEGORY_FIELD", "category")


# ==================================================
# 2. LOGGING
# ==================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger("embedding_refresh")


# ==================================================
# 3. DATA CLEANSING
# ==================================================

def clean_text(value):

    if value is None:
        return ""

    text = unescape(str(value))

    # Remove HTML tags
    text = re.sub(r"<[^>]+>", " ", text)

    # Normalize Unicode
    text = unicodedata.normalize("NFKC", text)

    # Remove control characters
    text = re.sub(r"[\x00-\x1f\x7f]", " ", text)

    # Normalize whitespace
    text = re.sub(r"\s+", " ", text)

    return text.strip()


# ==================================================
# 4. DATA STANDARDIZATION
# ==================================================

def standardize_product(row):

    product_id = clean_text(row.get(ID_FIELD))

    if not product_id:
        logger.warning("Skipping row: product ID missing")
        return None

    name = clean_text(row.get(NAME_FIELD))
    description = clean_text(row.get(DESCRIPTION_FIELD))
    brand = clean_text(row.get(BRAND_FIELD))
    category = clean_text(row.get(CATEGORY_FIELD))

    if not description:
        logger.warning(
            "Skipping product %s: description missing",
            product_id
        )
        return None

    # ==================================================
    # 5. DATA ENRICHMENT
    # ==================================================

    embedding_text = "\n".join([
        f"Product: {name}",
        f"Brand: {brand}",
        f"Category: {category}",
        f"Description: {description}"
    ])

    # ==================================================
    # 6. CONTENT HASH
    # ==================================================

    content_hash = hashlib.sha256(
        embedding_text.encode("utf-8")
    ).hexdigest()

    return {
        "product_id": product_id,
        "product_name": name,
        "description": description,
        "brand": brand,
        "category": category,
        "embedding_text": embedding_text,
        "description_hash": content_hash
    }


# ==================================================
# 7. ASTRA DB CONNECTION
# ==================================================

def connect_astra():

    if not ASTRA_ENDPOINT or not ASTRA_TOKEN:
        raise ValueError(
            "Missing Astra DB credentials in .env"
        )

    client = DataAPIClient()

    database = client.get_database(
        ASTRA_ENDPOINT,
        token=ASTRA_TOKEN
    )

    logger.info("Connected to Astra DB")

    return database


# ==================================================
# 8. CREATE TARGET COLLECTION IF REQUIRED
# ==================================================

def get_target_collection(database, dimension, dry_run):

    collections = database.list_collection_names()

    if TARGET_COLLECTION in collections:
        logger.info(
            "Collection '%s' already exists",
            TARGET_COLLECTION
        )
        return database.get_collection(TARGET_COLLECTION)

    if dry_run:
        logger.info(
            "DRY RUN: Collection '%s' does not exist. "
            "Would create it with dimension %s.",
            TARGET_COLLECTION,
            dimension
        )
        return None

    logger.info(
        "Creating vector collection '%s'",
        TARGET_COLLECTION
    )

    collection_definition = (
        CollectionDefinition.builder()
        .with_vector_dimension(dimension)
        .with_vector_metric(VectorMetric.COSINE)
        .build()
    )

    collection = database.create_collection(
        TARGET_COLLECTION,
        definition=collection_definition
    )

    logger.info("Target collection created successfully")

    return collection

# ==================================================
# 9. LOAD HUGGING FACE MODEL
# ==================================================

def load_model():

    logger.info("Loading Hugging Face model: %s", MODEL_NAME)

    model = SentenceTransformer(
        MODEL_NAME,
        device=DEVICE
    )

    dimension = model.get_sentence_embedding_dimension()

    logger.info(
        "Embedding model loaded. Vector dimension: %s",
        dimension
    )

    return model, dimension


# ==================================================
# 10. GENERATE EMBEDDINGS
# ==================================================

def generate_embeddings(model, products):

    texts = [
        product["embedding_text"]
        for product in products
    ]

    vectors = model.encode(
        texts,
        batch_size=BATCH_SIZE,
        show_progress_bar=False,
        normalize_embeddings=True
    )

    return vectors.tolist()


# ==================================================
# 11. CHECK EXISTING PRODUCT
# ==================================================

def get_existing_product(collection, product_id):

    return collection.find_one({
        "_id": product_id
    })


# ==================================================
# 12. UPSERT INTO ASTRA DB
# ==================================================

def upsert_product(collection, product, embedding):

    document = {
        "_id": product["product_id"],
        "product_id": product["product_id"],
        "product_name": product["product_name"],
        "description": product["description"],
        "brand": product["brand"],
        "category": product["category"],
        "embedding_text": product["embedding_text"],
        "description_hash": product["description_hash"],
        "embedding_model": MODEL_NAME,
        "$vector": embedding,
        "embedding_updated_at": time.strftime(
            "%Y-%m-%dT%H:%M:%SZ",
            time.gmtime()
        )
    }

    collection.replace_one(
        {"_id": product["product_id"]},
        document,
        upsert=True
    )


# ==================================================
# 13. PROCESS EMBEDDING BATCH
# ==================================================

def process_batch(
    pending,
    model,
    collection,
    stats,
    dry_run
):

    if not pending:
        return

    products = [
        item[0]
        for item in pending
    ]

    try:

        embeddings = generate_embeddings(
            model,
            products
        )

    except Exception:

        stats["failed"] += len(products)

        logger.exception("Embedding generation failed")

        return

    for (product, change_type), embedding in zip(
        pending,
        embeddings
    ):

        if dry_run:

            logger.info(
                "[DRY RUN] %s product: %s",
                change_type,
                product["product_id"]
            )

            stats[change_type] += 1

            continue

        try:

            upsert_product(
                collection,
                product,
                embedding
            )

            stats["written"] += 1
            stats[change_type] += 1

            logger.info(
                "Successfully upserted product: %s",
                product["product_id"]
            )

        except Exception:

            stats["failed"] += 1

            logger.exception(
                "Failed to write product %s",
                product["product_id"]
            )


# ==================================================
# 14. INCREMENTAL EMBEDDING REFRESH
# ==================================================

def refresh_embeddings(dry_run=False):

    if not CSV_FILE.exists():
        raise FileNotFoundError(
            f"Product CSV not found: {CSV_FILE}"
        )

    database = connect_astra()

    model, dimension = load_model()

    collection = get_target_collection(
        database,
        dimension,
        dry_run
    )

    stats = {
        "scanned": 0,
        "new": 0,
        "changed": 0,
        "unchanged": 0,
        "skipped": 0,
        "written": 0,
        "failed": 0
    }

    pending = []

    logger.info("Reading CSV: %s", CSV_FILE)

    with open(
        CSV_FILE,
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        if not reader.fieldnames:
            raise ValueError("CSV has no header row")

        required = [ID_FIELD, DESCRIPTION_FIELD]

        missing = [
            field for field in required
            if field not in reader.fieldnames
        ]

        if missing:
            raise ValueError(
                f"Missing CSV columns: {missing}. "
                f"Available columns: {reader.fieldnames}. "
                "Configure the CSV_*_FIELD variables in .env."
            )

        logger.info("CSV columns: %s", reader.fieldnames)

        for row in reader:

            stats["scanned"] += 1

            product = standardize_product(row)

            if product is None:
                stats["skipped"] += 1
                continue

            try:

                if collection is None:
                    change_type = "new"

                else:

                    existing = get_existing_product(
                        collection,
                        product["product_id"]
                    )

                    # NEW PRODUCT
                    if existing is None:

                        change_type = "new"

                    # CHANGED PRODUCT
                    elif (
                        existing.get("description_hash")
                        != product["description_hash"]
                        or not existing.get("$vector")
                    ):

                        change_type = "changed"

                    # UNCHANGED PRODUCT
                    else:

                        stats["unchanged"] += 1
                        continue

                pending.append((product, change_type))

                if len(pending) >= BATCH_SIZE:

                    process_batch(
                        pending,
                        model,
                        collection,
                        stats,
                        dry_run
                    )

                    pending.clear()

            except Exception:

                stats["failed"] += 1

                logger.exception(
                    "Failed processing product %s",
                    product["product_id"]
                )

    # Process remaining records
    if pending:

        process_batch(
            pending,
            model,
            collection,
            stats,
            dry_run
        )

    logger.info("=" * 50)
    logger.info("INCREMENTAL REFRESH SUMMARY")
    logger.info("=" * 50)

    for key, value in stats.items():
        logger.info("%s: %s", key.upper(), value)

    return stats


# ==================================================
# 15. MAIN
# ==================================================

def main():

    parser = argparse.ArgumentParser(
        description="Incremental Product Embedding Refresh"
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview changes without writing to Astra DB"
    )

    args = parser.parse_args()

    try:

        refresh_embeddings(
            dry_run=args.dry_run
        )

    except Exception:

        logger.exception("Embedding refresh failed")

        raise SystemExit(1)


if __name__ == "__main__":
    main()
