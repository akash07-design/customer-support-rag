"""
vectorstore.py
--------------
Manages a local FAISS vector index: building it from embedded chunks,
persisting it to disk, loading it back, and running similarity search
at query time.

FAISS is 100% free and runs entirely on the local machine/server -
no external vector database service is required.
"""

import os
import pickle
import faiss
import numpy as np
from typing import List, Dict, Tuple

from utils.embeddings import embed_texts, embed_query

VECTORSTORE_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "vectorstore")
INDEX_PATH = os.path.join(VECTORSTORE_DIR, "faiss_index.bin")
METADATA_PATH = os.path.join(VECTORSTORE_DIR, "metadata.pkl")

EMBEDDING_DIM = 384  # matches all-MiniLM-L6-v2 output size


class VectorStore:
    """
    Wraps a FAISS IndexFlatIP (inner product == cosine similarity since
    embeddings are normalized) plus a parallel metadata list that keeps
    track of which text/source each vector belongs to.
    """

    def __init__(self):
        self.index = faiss.IndexFlatIP(EMBEDDING_DIM)
        self.metadata: List[Dict] = []
        self._load_if_exists()

    def _load_if_exists(self):
        """Load a previously persisted index + metadata from disk, if present."""
        if os.path.exists(INDEX_PATH) and os.path.exists(METADATA_PATH):
            self.index = faiss.read_index(INDEX_PATH)
            with open(METADATA_PATH, "rb") as f:
                self.metadata = pickle.load(f)

    def save(self):
        """Persist the current index + metadata to disk."""
        os.makedirs(VECTORSTORE_DIR, exist_ok=True)
        faiss.write_index(self.index, INDEX_PATH)
        with open(METADATA_PATH, "wb") as f:
            pickle.dump(self.metadata, f)

    def add_documents(self, chunks: List[Dict]):
        """
        Embed and add a list of {"text", "source", "chunk_id"} dicts to the index.
        """
        if not chunks:
            return

        texts = [c["text"] for c in chunks]
        vectors = embed_texts(texts)
        self.index.add(vectors)
        self.metadata.extend(chunks)
        self.save()

    def similarity_search(self, query: str, top_k: int = 4) -> List[Tuple[Dict, float]]:
        """
        Retrieve the top_k most relevant chunks for a given query.

        Returns:
            List of (chunk_metadata, similarity_score) tuples, best first.
        """
        if self.index.ntotal == 0:
            return []

        query_vector = embed_query(query)
        top_k = min(top_k, self.index.ntotal)
        scores, indices = self.index.search(query_vector, top_k)

        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx == -1:
                continue
            results.append((self.metadata[idx], float(score)))
        return results

    def list_sources(self) -> List[str]:
        """Return a de-duplicated list of all uploaded document names."""
        return sorted({m["source"] for m in self.metadata})

    def clear(self):
        """Wipe the index and metadata completely (used by the 'Clear KB' action)."""
        self.index = faiss.IndexFlatIP(EMBEDDING_DIM)
        self.metadata = []
        if os.path.exists(INDEX_PATH):
            os.remove(INDEX_PATH)
        if os.path.exists(METADATA_PATH):
            os.remove(METADATA_PATH)

    @property
    def total_chunks(self) -> int:
        return self.index.ntotal


# Single shared instance used across the Flask app (simple in-process cache)
_store_instance = None


def get_vectorstore() -> VectorStore:
    global _store_instance
    if _store_instance is None:
        _store_instance = VectorStore()
    return _store_instance
