"""
embeddings.py
-------------
Thin wrapper around a free, local Sentence-Transformers model used to turn
text chunks (and user queries) into dense vector embeddings.

Model: "all-MiniLM-L6-v2"
    - 100% free, runs locally, no API key required
    - 384-dimensional embeddings, fast on CPU
    - Great accuracy/speed tradeoff for RAG retrieval
"""

import numpy as np
from typing import List
from sentence_transformers import SentenceTransformer

_MODEL_NAME = "all-MiniLM-L6-v2"
_model_instance = None


def get_embedding_model() -> SentenceTransformer:
    """
    Lazily load and cache the Sentence-Transformers model so it is only
    loaded into memory once per process (loading takes a couple of seconds).
    """
    global _model_instance
    if _model_instance is None:
        _model_instance = SentenceTransformer(_MODEL_NAME)
    return _model_instance


def embed_texts(texts: List[str]) -> np.ndarray:
    """
    Convert a list of text chunks into embedding vectors.

    Args:
        texts: list of strings (document chunks)

    Returns:
        numpy array of shape (len(texts), embedding_dim), float32,
        L2-normalized (so cosine similarity == dot product for FAISS).
    """
    model = get_embedding_model()
    embeddings = model.encode(
        texts,
        show_progress_bar=False,
        convert_to_numpy=True,
        normalize_embeddings=True,
    )
    return embeddings.astype("float32")


def embed_query(query: str) -> np.ndarray:
    """
    Convert a single user query into an embedding vector.

    Args:
        query: the raw user question

    Returns:
        numpy array of shape (1, embedding_dim), float32, L2-normalized.
    """
    return embed_texts([query])
