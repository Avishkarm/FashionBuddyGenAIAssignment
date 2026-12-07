import warnings
import os

from dotenv import load_dotenv
from astrapy import DataAPIClient
from llama_index.embeddings.huggingface import HuggingFaceEmbedding

# ---------------------------------------------------
# Load Environment Variables
# ---------------------------------------------------

load_dotenv()

# ---------------------------------------------------
# Suppress HF warnings
# ---------------------------------------------------

warnings.filterwarnings(
    "ignore",
    category=FutureWarning,
    module="huggingface_hub"
)

# ---------------------------------------------------
# Configuration
# ---------------------------------------------------

COLLECTION_NAME = "products"
KEYSPACE = "fashionbuddy"
VECTOR_DIMENSION = 384

# ---------------------------------------------------
# Astra DB Configuration
# ---------------------------------------------------

ASTRA_DB_API_ENDPOINT = os.getenv(
    "ASTRA_DB_API_ENDPOINT"
)

ASTRA_DB_APPLICATION_TOKEN = os.getenv(
    "ASTRA_DB_APPLICATION_TOKEN"
)

# ---------------------------------------------------
# Validate configuration
# ---------------------------------------------------

if not ASTRA_DB_API_ENDPOINT:
    raise ValueError(
        "ASTRA_DB_API_ENDPOINT is not configured"
    )

if not ASTRA_DB_APPLICATION_TOKEN:
    raise ValueError(
        "ASTRA_DB_APPLICATION_TOKEN is not configured"
    )

# ---------------------------------------------------
# Initialize Embedding Model
# ---------------------------------------------------

print("Loading embedding model...")

embed_model = HuggingFaceEmbedding(
    model_name="BAAI/bge-small-en-v1.5"
)

print("Embedding model loaded")

# ---------------------------------------------------
# Connect to Astra DB
# ---------------------------------------------------

print("Connecting to Astra DB...")

client = DataAPIClient()

database = client.get_database(
    ASTRA_DB_API_ENDPOINT,
    token=ASTRA_DB_APPLICATION_TOKEN
)

print("Connected")

# ---------------------------------------------------
# Check Existing Collections
# ---------------------------------------------------

try:

    existing_collections = list(
        database.list_collection_names(
            keyspace=KEYSPACE
        )
    )

except Exception as ex:

    print(
        f"Unable to retrieve collections: {ex}"
    )

    existing_collections = []

print(
    f"Existing collections: {existing_collections}"
)

# ---------------------------------------------------
# Create Collection If Missing
# ---------------------------------------------------

if COLLECTION_NAME not in existing_collections:

    print(
        f"Collection '{COLLECTION_NAME}' does not exist."
    )

    print("Creating collection...")

    try:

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

        print(
            f"Collection '{COLLECTION_NAME}' created."
        )

    except Exception as create_error:

        print(
            "Failed to create collection:"
        )

        print(create_error)

        raise

else:

    print(
        f"Using existing collection "
        f"'{COLLECTION_NAME}'"
    )

    collection = database.get_collection(
        COLLECTION_NAME,
        keyspace=KEYSPACE
    )

# ---------------------------------------------------
# Product Data
# ---------------------------------------------------

product_descriptions = [
    "Under colors of Benetton Men White Boxer Trunks",
    "Turtle Men Check Red Shirt",
    "United Colors of Benetton Men White Check Shirt",
    "United Colors of Benetton Men Check White Shirts",
    "Wrangler Men Broad Blue Shirt"
]

# ---------------------------------------------------
# Insert Sample Data
# ---------------------------------------------------

print(
    "\nGenerating embeddings and inserting data..."
)

for i, description in enumerate(
    product_descriptions,
    start=1
):

    embedding = embed_model.get_text_embedding(
        description
    )

    document = {

        "_id": f"P{i:05d}",

        "product_id": i,

        "description": description,

        "$vector": embedding
    }

    try:

        collection.insert_one(document)

        print(
            f"Inserted product "
            f"{document['_id']}"
        )

    except Exception as ex:

        print(
            f"Failed to insert "
            f"{document['_id']}: {ex}"
        )

# ---------------------------------------------------
# Verify Inserts
# ---------------------------------------------------

print("\nReading documents...")

try:

    results = collection.find(
        limit=5
    )

    for row in results:

        print(
            f"{row.get('_id')} : "
            f"{row.get('description')}"
        )

except Exception as ex:

    print(
        f"Query failed: {ex}"
    )

print(
    "\nCollection setup completed successfully."
)