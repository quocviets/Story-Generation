"""Unit tests for the Retriever module."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from app.retriever.retriever import Retriever


def test_retrieve_success() -> None:
    """Verify that retrieve calls embed_query and search, returning structured results."""
    # 1. Setup mock embedding provider and vector store
    mock_embedding_provider = MagicMock()
    mock_embedding = [0.1, 0.2, 0.3]
    mock_embedding_provider.embed_query.return_value = mock_embedding

    mock_vector_store = MagicMock()
    mock_search_results = [
        {
            "id": "doc_1",
            "content": "Tiêu gia ở Ô Thản thành.",
            "metadata": {
                "story_id": "Story_001",
                "chapter": 1,
                "chunk_id": 10,
                "title": "Chương 1",
                "source": "book.txt",
            },
            "distance": 0.15,
        }
    ]
    mock_vector_store.search.return_value = mock_search_results

    # 2. Instantiate Retriever and execute
    retriever = Retriever(
        embedding_provider=mock_embedding_provider,
        vector_store=mock_vector_store,
    )
    query = "Tiêu gia Ô Thản thành"
    top_k = 3
    results = retriever.retrieve(query, top_k=top_k)

    # 3. Assertions
    mock_embedding_provider.embed_query.assert_called_once_with(query)
    mock_vector_store.search.assert_called_once_with(mock_embedding, top_k=top_k)

    assert len(results) == 1
    assert results[0]["id"] == "doc_1"
    assert results[0]["content"] == "Tiêu gia ở Ô Thản thành."
    assert results[0]["metadata"]["story_id"] == "Story_001"
    assert results[0]["metadata"]["chapter"] == 1
    assert results[0]["metadata"]["chunk_id"] == 10
    assert results[0]["metadata"]["title"] == "Chương 1"
    assert results[0]["metadata"]["source"] == "book.txt"
    assert results[0]["distance"] == 0.15


def test_retrieve_validation_errors() -> None:
    """Verify that retrieve raises ValueError for empty query or invalid top_k."""
    mock_embedding_provider = MagicMock()
    mock_vector_store = MagicMock()
    retriever = Retriever(mock_embedding_provider, mock_vector_store)

    # Empty query
    with pytest.raises(ValueError, match="query cannot be empty"):
        retriever.retrieve("", top_k=5)

    # Whitespace query
    with pytest.raises(ValueError, match="query cannot be empty"):
        retriever.retrieve("   ", top_k=5)

    # top_k <= 0
    with pytest.raises(ValueError, match="top_k must be greater than 0"):
        retriever.retrieve("Query", top_k=0)

    with pytest.raises(ValueError, match="top_k must be greater than 0"):
        retriever.retrieve("Query", top_k=-1)

    # Ensure no calls were made to dependencies
    mock_embedding_provider.embed_query.assert_not_called()
    mock_vector_store.search.assert_not_called()


def test_retrieve_embedding_error_propagation() -> None:
    """Verify that errors raised by the embedding provider are propagated."""
    mock_embedding_provider = MagicMock()
    mock_embedding_provider.embed_query.side_effect = RuntimeError("Embedding model offline")

    mock_vector_store = MagicMock()
    retriever = Retriever(mock_embedding_provider, mock_vector_store)

    with pytest.raises(RuntimeError, match="Embedding model offline"):
        retriever.retrieve("Query", top_k=5)

    mock_embedding_provider.embed_query.assert_called_once_with("Query")
    mock_vector_store.search.assert_not_called()


def test_retrieve_vector_store_error_propagation() -> None:
    """Verify that errors raised by the vector store are propagated."""
    mock_embedding_provider = MagicMock()
    mock_embedding = [0.1, 0.2, 0.3]
    mock_embedding_provider.embed_query.return_value = mock_embedding

    mock_vector_store = MagicMock()
    mock_vector_store.search.side_effect = ConnectionError("Postgres unreachable")

    retriever = Retriever(mock_embedding_provider, mock_vector_store)

    with pytest.raises(ConnectionError, match="Postgres unreachable"):
        retriever.retrieve("Query", top_k=5)

    mock_embedding_provider.embed_query.assert_called_once_with("Query")
    mock_vector_store.search.assert_called_once_with(mock_embedding, top_k=5)
