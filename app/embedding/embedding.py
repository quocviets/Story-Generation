"""SentenceTransformer embedding module -- wraps local all-MiniLM-L6-v2.

Per docs/workflow/embedding/step1-contract.md:
- Initialized with local SentenceTransformer model.
- Exposes embed_query, embed_texts, and embed_chunks.
- Enforces input validations.
"""

from __future__ import annotations

import logging
from typing import Any

from sentence_transformers import SentenceTransformer

logger = logging.getLogger(__name__)


class SentenceTransformerEmbedding:
    """Wrapper around SentenceTransformer model for generating text embeddings."""

    def __init__(self, model_name: str = "all-MiniLM-L6-v2") -> None:
        """Initialize the model.

        Args:
            model_name (str, default='all-MiniLM-L6-v2'): Name of model to load.
        """
        logger.info("Initializing SentenceTransformer model: %s", model_name)
        self.model = SentenceTransformer(model_name)

    def embed_query(self, text: str) -> list[float]:
        """Generate a single 384-dimensional vector embedding for a query.

        Args:
            text (str): Query string.

        Returns:
            list[float]: Vector list.

        Raises:
            ValueError: If input is empty or whitespace only.
        """
        if not text or not text.strip():
            raise ValueError("Input text query cannot be empty.")

        embedding = self.model.encode(text, convert_to_numpy=True)
        return [float(x) for x in embedding]

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Generate a list of 384-dimensional vector embeddings for a list of strings.

        Args:
            texts (list[str]): Batch text list.

        Returns:
            list[list[float]]: List of vector lists.
        """
        if not texts:
            return []

        embeddings = self.model.encode(texts, convert_to_numpy=True)
        return [[float(x) for x in emb] for emb in embeddings]

    def embed_chunks(self, chunks: list[dict[str, Any]]) -> list[list[float]]:
        """Generate a list of embeddings by extracting the 'content' key from chunks.

        Args:
            chunks (list[dict]): List of story chunk dicts containing 'content'.

        Returns:
            list[list[float]]: List of vector lists.
        """
        texts = [chunk.get("content", "") for chunk in chunks]
        return self.embed_texts(texts)
