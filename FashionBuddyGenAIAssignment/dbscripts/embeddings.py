import warnings
import os
import pandas as pd

from dotenv import load_dotenv

from astrapy import DataAPIClient

from llama_index.embeddings.huggingface import (
    HuggingFaceEmbedding
)

# -------------------------------------------------------
# Load environment variables
# -------------------------------------------------------

load_dotenv()

# -------------------------------------------------------
# Suppress HF warnings
# -------------------------------------------------------

warnings.filterwarnings(
    "ignore",
    category=FutureWarning,
    module="huggingface_hub"
)

# -------------------------------------------------------
# Configuration
# -------------------------------------------------------

CSV_FILE = "data/product_catalog.csv"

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
# Embedding Model
# -------------------------------------------------------

print("Loading embedding model...")

embed_model = HuggingFaceEmbedding(
    model_name="BAAI/bge-small-en-v1.5"
)

print("Embedding model loaded")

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

# -------------------------------------------------------
# Create Collection
# -------------------------------------------------------

if COLLECTION_NAME not in collections:

    print(
        f"Creating collection "
        f"'{COLLECTION_NAME}'..."
    )

    collection = database.create_collection(
        COLLECTION_NAME,
        definition={
            "vector": {
                "dimension": VECTOR_DIMENSION,
                "metric": "cosine"
            }
        },
        keyspace=KEYSPACE
    )

    print("Collection created")

else:

    print(
        f"Using existing collection "
        f"'{COLLECTION_NAME}'"
    )

    collection = database.get_collection(
        COLLECTION_NAME,
        keyspace=KEYSPACE
    )

# -------------------------------------------------------
# Load CSV
# -------------------------------------------------------

df = pd.read_csv(CSV_FILE)

print(
    f"Loaded {len(df)} products"
)

# only first 5 initially

df = df.head(LIMIT_ROWS)

# -------------------------------------------------------
# Insert Products
# -------------------------------------------------------

inserted = 0

for _, row in df.iterrows():

    description = str(
        row["description"]
    )

    embedding = (
        embed_model.get_text_embedding(
            description
        )
    )

    document = {

        "_id": row["product_id"],

        "product_id": row["product_id"],

        "name": row["name"],

        "category": row["category"],

        "brand": row["brand"],

        "description": row["description"],

        "price": float(row["price"]),

        "image_url": row["image_url"],

        "product_url": row["product_url"],

        # Vector used for similarity search
        "$vector": embedding,

        # Optional: Keep a copy
        "description_embedding": embedding
    }

    try:

        collection.insert_one(
            document
        )

        inserted += 1

        print(
            f"Inserted "
            f"{row['product_id']}"
        )

    except Exception as ex:

        print(
            f"Failed: "
            f"{row['product_id']} "
            f"{str(ex)}"
        )

# -------------------------------------------------------
# Verify Inserts
# -------------------------------------------------------

print(
    f"\nInserted {inserted} products"
)

print("\nSample Query")

for doc in collection.find(
    limit=5
):

    print(
        doc["product_id"],
        doc["name"]
    )

print("\nCompleted.")