"""
GetSimilarProducts.py

This script performs cosine similarity search on product embeddings stored in Astra DB.
It retrieves the top N similar products based on a given product description.

Usage:
    python GetSimilarProducts.py "product description"
    python GetSimilarProducts.py --description "elegant black formal evening gown"
    python GetSimilarProducts.py --description "product" --top-k 5

"""

import warnings
import os
import sys
import argparse
from typing import List, Dict, Any

from dotenv import load_dotenv
from astrapy import DataAPIClient
from llama_index.embeddings.huggingface import HuggingFaceEmbedding

# ---------------------------------------------------
# Load Environment Variables
# ---------------------------------------------------

# Load from .env file in current directory and parent directories
load_dotenv(verbose=True)

# Also try loading from common locations
env_paths = [
    ".env",
    "../.env",
    "../../.env",
    os.path.join(os.path.expanduser("~"), ".env")
]

for env_path in env_paths:
    if os.path.exists(env_path):
        load_dotenv(env_path, verbose=False)

# ---------------------------------------------------
# Suppress HF warnings
# ---------------------------------------------------

warnings.filterwarnings(
    "ignore",
    category=FutureWarning,
    module="huggingface_hub"
)


# ---------------------------------------------------
# Configuration Class
# ---------------------------------------------------

class Config:
    """Configuration for similarity search"""

    COLLECTION_NAME = os.getenv(
        "COLLECTION_NAME",
        "product_catalogs"
    )

    KEYSPACE = os.getenv(
        "KEYSPACE",
        "fashionbuddy"
    )

    VECTOR_DIMENSION = 384

    DEFAULT_TOP_K = 3

    ASTRA_DB_API_ENDPOINT = os.getenv(
        "ASTRA_DB_API_ENDPOINT"
    )

    ASTRA_DB_APPLICATION_TOKEN = os.getenv(
        "ASTRA_DB_APPLICATION_TOKEN"
    )

    EMBEDDING_MODEL = "BAAI/bge-small-en-v1.5"

    @classmethod
    def validate(cls) -> None:
        """Validate configuration"""
        errors = []

        if not cls.ASTRA_DB_API_ENDPOINT:
            errors.append(
                "ASTRA_DB_API_ENDPOINT environment variable not set"
            )

        if not cls.ASTRA_DB_APPLICATION_TOKEN:
            errors.append(
                "ASTRA_DB_APPLICATION_TOKEN environment variable not set"
            )

        if errors:
            error_msg = "\n".join([f"  • {err}" for err in errors])
            raise ValueError(
                f"Configuration validation failed:\n{error_msg}\n\n"
                f"Please ensure your .env file contains:\n"
                f"  ASTRA_DB_API_ENDPOINT=<your-endpoint>\n"
                f"  ASTRA_DB_APPLICATION_TOKEN=<your-token>"
            )


# ---------------------------------------------------
# SimilarProductsSearcher Class
# ---------------------------------------------------

class SimilarProductsSearcher:
    """
    Performs cosine similarity search on product embeddings in Astra DB.
    """

    def __init__(self):
        """Initialize the searcher with Astra DB connection and embedding model"""
        self.config = Config()
        self.config.validate()

        # Initialize embedding model
        print("Loading embedding model...")
        hf_token = os.getenv("HF_TOKEN")
        self.embed_model = HuggingFaceEmbedding(
            model_name=self.config.EMBEDDING_MODEL,
            token=hf_token
        )
        print("✓ Embedding model loaded")

        # Initialize Astra DB connection
        print("Connecting to Astra DB...")
        self.client = DataAPIClient()
        self.database = self.client.get_database(
            self.config.ASTRA_DB_API_ENDPOINT,
            token=self.config.ASTRA_DB_APPLICATION_TOKEN
        )
        print("✓ Connected to Astra DB")

        # Get collection
        try:
            self.collection = self.database.get_collection(
                self.config.COLLECTION_NAME,
                keyspace=self.config.KEYSPACE
            )
            print(
                f"✓ Connected to collection '{self.config.COLLECTION_NAME}'"
            )
        except Exception as ex:
            print(
                f"✗ Error accessing collection '{self.config.COLLECTION_NAME}': {ex}"
            )
            raise

    def search(
        self,
        description: str,
        top_k: int = None
    ) -> List[Dict[str, Any]]:
        """
        Search for similar products using cosine similarity.

        Args:
            description (str): Product description to search for
            top_k (int): Number of top similar products to return.
                        Defaults to Config.DEFAULT_TOP_K

        Returns:
            List[Dict[str, Any]]: List of top K similar products

        Raises:
            ValueError: If description is empty
            Exception: If search operation fails
        """

        if not description or not description.strip():
            raise ValueError("Description cannot be empty")

        if top_k is None:
            top_k = self.config.DEFAULT_TOP_K

        # Generate embedding for input description
        print(f"\nGenerating embedding for query...")
        try:
            query_embedding = self.embed_model.get_text_embedding(
                description.strip()
            )
            print("✓ Embedding generated")
        except Exception as ex:
            print(f"✗ Error generating embedding: {ex}")
            raise

        # Perform vector similarity search
        print(f"Searching for top {top_k} similar products...")
        try:
            results = self.collection.find(
                filter={},
                sort={"$vector": query_embedding},
                limit=top_k
            )

            # Format results
            similar_products = []
            for idx, product in enumerate(results, 1):
                similar_products.append({
                    "rank": idx,
                    "product_id": product.get("product_id", "N/A"),
                    "name": product.get("name", "N/A"),
                    "brand": product.get("brand", "N/A"),
                    "category": product.get("category", "N/A"),
                    "description": product.get("description", "N/A"),
                    "price": product.get("price", "N/A"),
                    "image_url": product.get("image_url", "N/A"),
                    "product_url": product.get("product_url", "N/A"),
                })

            print(f"✓ Found {len(similar_products)} similar products")
            return similar_products

        except Exception as ex:
            print(f"✗ Error during similarity search: {ex}")
            raise

    @staticmethod
    def display_results(
        description: str,
        results: List[Dict[str, Any]]
    ) -> None:
        """
        Display search results in a formatted manner.

        Args:
            description (str): Original search description
            results (List[Dict[str, Any]]): List of similar products
        """

        print("\n" + "=" * 100)
        print("COSINE SIMILARITY SEARCH RESULTS")
        print("=" * 100)
        print(f"Query Description: {description}\n")

        if not results:
            print("No similar products found.")
            return

        for product in results:
            print(f"Rank #{product['rank']}")
            print("-" * 100)
            print(f"  Product ID:   {product['product_id']}")
            print(f"  Name:         {product['name']}")
            print(f"  Brand:        {product['brand']}")
            print(f"  Category:     {product['category']}")
            print(f"  Price:        ${product['price']}")
            print(f"  Description:  {product['description']}")
            print(f"  Image URL:    {product['image_url']}")
            print(f"  Product URL:  {product['product_url']}")
            print()


# ---------------------------------------------------
# Command Line Argument Parser
# ---------------------------------------------------

def parse_arguments():
    """Parse command line arguments"""
    parser = argparse.ArgumentParser(
        description="Find similar products using cosine similarity search"
    )

    parser.add_argument(
        "description",
        nargs="?",
        help="Product description to search for"
    )

    parser.add_argument(
        "--description",
        "-d",
        dest="description_arg",
        help="Product description to search for (alternative)"
    )

    parser.add_argument(
        "--top-k",
        "-k",
        type=int,
        default=Config.DEFAULT_TOP_K,
        help=f"Number of top similar products to return (default: {Config.DEFAULT_TOP_K})"
    )

    return parser.parse_args()


# ---------------------------------------------------
# Main Execution
# ---------------------------------------------------

def main():
    """Main function"""

    # Parse arguments
    args = parse_arguments()

    # Determine description from positional or named argument
    description = args.description_arg or args.description

    if not description:
        # Default test description
        description = "elegant black formal evening gown with elegant beading"
        print("No description provided. Using default: ")
        print(f"  '{description}'")

    try:
        # Initialize searcher
        searcher = SimilarProductsSearcher()

        # Perform search
        results = searcher.search(
            description,
            top_k=args.top_k
        )

        # Display results
        SimilarProductsSearcher.display_results(
            description,
            results
        )

        print("=" * 100)
        print("✓ Search completed successfully.")
        return 0

    except Exception as ex:
        print(f"\n✗ Error: {ex}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
