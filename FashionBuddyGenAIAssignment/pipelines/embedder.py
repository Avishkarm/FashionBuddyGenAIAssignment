"""Generate embeddings with the Hugging Face model named in .env."""

from functools import lru_cache

from pipelines import config


@lru_cache(maxsize=1)
def load_model():
    # Imported here because it is slow, and Airflow re-parses DAG files often.
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(config.MODEL_NAME, device=config.DEVICE)


def embed(texts):
    """Return one normalized vector (list of floats) per text."""
    vectors = load_model().encode(
        texts,
        batch_size=config.BATCH_SIZE,
        normalize_embeddings=True,
        show_progress_bar=False,
    )
    return vectors.tolist()
