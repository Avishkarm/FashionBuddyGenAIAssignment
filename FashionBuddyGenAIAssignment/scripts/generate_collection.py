import os
import pandas as pd

from astrapy import DataAPIClient
from astrapy.info import CollectionDefinition

from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from dotenv import load_dotenv
import os

load_dotenv()
# -----------------------------------------------------
# CONFIGURATION
# -----------------------------------------------------

CSV_FILE = "data/product_catalog.csv"

COLLECTION_NAME = "product_catalogs"

KEYSPACE = os.environ["ASTRA_DB_KEYSPACE"]

VECTOR_DIMENSION = 384

DOCUMENT_LIMIT = 5

# -----------------------------------------------------
# ASTRA DB
# -----------------------------------------------------

ASTRA_DB_API_ENDPOINT = os.environ[
    "ASTRA_DB_API_ENDPOINT"
]

ASTRA_DB_APPLICATION_TOKEN = os.environ[
    "ASTRA_DB_APPLICATION_TOKEN"
]

# -----------------------------------------------------
# EMBEDDING MODEL
# -----------------------------------------------------

print("Loading embedding model...")

embed_model = HuggingFaceEmbedding(
    model_name="BAAI/bge-small-en-v1.5"
)

print("Embedding model loaded")

# -----------------------------------------------------
# CONNECT TO ASTRA
# -----------------------------------------------------

print("Connecting to Astra DB...")

client = DataAPIClient()

database = client.get_database(
    ASTRA_DB_API_ENDPOINT,
    token=ASTRA_DB_APPLICATION_TOKEN
)

print("Connected")

# -----------------------------------------------------
# CREATE VECTOR COLLECTION
# -----------------------------------------------------

try:

    collection = database.get_collection(
        COLLECTION_NAME,
        keyspace=KEYSPACE
    )

    print(
        f"Collection '{COLLECTION_NAME}' already exists"
    )

except Exception:

    print(
        f"Creating collection '{COLLECTION_NAME}'..."
    )

    collection = database.create_collection(
        COLLECTION_NAME,
        definition=CollectionDefinition.vector(
            dimension=VECTOR_DIMENSION,
            metric="cosine"
        ),
        keyspace=KEYSPACE,
    )

    print(
        f"Collection '{COLLECTION_NAME}' created"
    )

# -----------------------------------------------------
# LOAD CSV
# -----------------------------------------------------

df = pd.read_csv(CSV_FILE)

print(
    f"Loaded {len(df)} products"
)

df = df.head(DOCUMENT_LIMIT)

# -----------------------------------------------------
# INSERT DOCUMENTS
# -----------------------------------------------------

inserted = 0

for _, row in df.iterrows():

    embedding = embed_model.get_text_embedding(
        row["description"]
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

        "$vector": embedding
    }

    try:

        collection.insert_one(document)

        inserted += 1

        print(
            f"Inserted {row['product_id']}"
        )

    except Exception as ex:

        print(
            f"Failed to insert "
            f"{row['product_id']} : {ex}"
        )

# -----------------------------------------------------
# SUMMARY
# -----------------------------------------------------

print()

print(
    f"Inserted {inserted} documents "
    f"into collection '{COLLECTION_NAME}'"
)

print("Done.")