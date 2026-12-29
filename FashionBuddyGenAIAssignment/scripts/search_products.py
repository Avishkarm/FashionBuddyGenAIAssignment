"""TASK-6: Search the catalog, and log the query, results and feedback.

    python scripts/search_products.py "blue denim jacket"
    python scripts/search_products.py            (keeps asking for searches)
"""

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pipelines import astra_store, embedder, search_log  # noqa: E402


def search(query, limit):
    """Run one search, log it, and return (query_id, products)."""
    started = time.perf_counter()
    products = astra_store.similar_products(embedder.embed([query])[0], limit)
    latency_ms = round((time.perf_counter() - started) * 1000)
    return search_log.log_search(query, products, latency_ms), products


def ask_feedback(query_id, products):
    answer = input("\nWere these results helpful? [y/n, Enter to skip] ").strip().lower()
    if answer not in ("y", "n"):
        return
    number = input("Is that about one product? [its number, Enter for all] ").strip()
    product_id = None
    if number.isdecimal() and 1 <= int(number) <= len(products):
        product_id = products[int(number) - 1]["_id"]
    comment = input("Any comment? [Enter to skip] ").strip() or None
    rating = "helpful" if answer == "y" else "not_helpful"
    search_log.log_feedback(query_id, rating, product_id, comment)
    print("Feedback saved.")


def main():
    parser = argparse.ArgumentParser(description="Search the FashionBuddy catalog")
    parser.add_argument("query", nargs="?", help="what to search for")
    parser.add_argument("--limit", type=int, default=5, help="products to return")
    args = parser.parse_args()

    print("Loading the embedding model...")
    embedder.load_model()

    query = args.query
    while True:
        query = (query or input("\nSearch for (Enter to quit): ")).strip()
        if not query:
            break
        query_id, products = search(query, args.limit)
        print(f"\nResults for '{query}' (logged as query {query_id})")
        for number, p in enumerate(products, start=1):
            print(f"  {number}. {p['_id']}  {p.get('name')}  "
                  f"${p.get('price')}  similarity {p['$similarity']:.3f}")
        if sys.stdin.isatty():
            ask_feedback(query_id, products)
        if args.query:
            break
        query = None


if __name__ == "__main__":
    main()
