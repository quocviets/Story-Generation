"""Retriever module -- semantic context search business logic.

Per docs/workflow/retriever/step1-contract.md:
- Calls embedding_provider to convert text query to vector.
- Queries vector_store with embedding to find matching documents.
- Performs validations and error propagation.
"""

from __future__ import annotations

from typing import Any


class Retriever:
    """Stateless retriever that acts as the coordinator for semantic context searches."""

    def __init__(self, embedding_provider: Any, vector_store: Any) -> None:
        """Initialize the Retriever with its dependencies.

        Args:
            embedding_provider: Object exposing `embed_query(text: str) -> list[float]`.
            vector_store: Object exposing `search(query_embedding: list[float], top_k: int) -> list[dict]`.
        """
        self.embedding_provider = embedding_provider
        self.vector_store = vector_store

    def retrieve(self, query: str, top_k: int = 5) -> list[dict[str, Any]]:
        """Retrieve top_k semantic context matches for the given query.

        Args:
            query (str): The search text query.
            top_k (int, default=5): The number of top results to retrieve.

        Returns:
            list[dict]: List of retrieved document dictionaries containing id, content, metadata, and distance.

        Raises:
            ValueError: If query is empty or whitespace only, or if top_k is <= 0.
        """
        if not query or not query.strip():
            raise ValueError("query cannot be empty or only whitespace.")

        if top_k <= 0:
            raise ValueError("top_k must be greater than 0.")

        # 1. Convert text query into vector embedding
        query_embedding = self.embedding_provider.embed_query(query)

        # 2. Search the vector store using the generated embedding
        raw_results = self.vector_store.search(query_embedding, top_k=top_k)

        # 3. Format and validate returned results to match the contract output shape
        results = []
        for res in raw_results:
            formatted_res = {
                "id": str(res.get("id", "")),
                "content": str(res.get("content", "")),
                "metadata": dict(res.get("metadata", {})),
                "distance": float(res.get("distance", 0.0)),
            }
            results.append(formatted_res)

        return results
