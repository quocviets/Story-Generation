"""Unit tests for the Embedding module."""

from __future__ import annotations

import pytest

from app.embedding.embedding import SentenceTransformerEmbedding


def test_embedding_initialization() -> None:
    """Verify that SentenceTransformerEmbedding initializes successfully."""
    provider = SentenceTransformerEmbedding()
    assert provider.model is not None


def test_embed_query_success() -> None:
    """Verify that embed_query returns a 384-dimensional list of floats."""
    provider = SentenceTransformerEmbedding()
    embedding = provider.embed_query("Tiêu Viêm đột phá.")
    
    assert isinstance(embedding, list)
    assert len(embedding) == 384
    assert all(isinstance(x, float) for x in embedding)


def test_embed_query_validation_error() -> None:
    """Verify that embed_query raises ValueError for invalid inputs."""
    provider = SentenceTransformerEmbedding()
    
    with pytest.raises(ValueError, match="Input text query cannot be empty"):
        provider.embed_query("")
        
    with pytest.raises(ValueError, match="Input text query cannot be empty"):
        provider.embed_query("    ")


def test_embed_texts_success() -> None:
    """Verify that embed_texts returns correct dimensions for batch lists."""
    provider = SentenceTransformerEmbedding()
    texts = ["Hành trình rèn luyện", "Đấu khí cực thịnh"]
    embeddings = provider.embed_texts(texts)
    
    assert isinstance(embeddings, list)
    assert len(embeddings) == 2
    assert all(len(emb) == 384 for emb in embeddings)
    assert all(all(isinstance(x, float) for x in emb) for emb in embeddings)


def test_embed_texts_empty() -> None:
    """Verify that embed_texts returns empty list for empty input."""
    provider = SentenceTransformerEmbedding()
    assert provider.embed_texts([]) == []


def test_embed_chunks_success() -> None:
    """Verify that embed_chunks extracts 'content' key and embeds correctly."""
    provider = SentenceTransformerEmbedding()
    chunks = [
        {"content": "Chương 1 nội dung.", "story_id": "story_01"},
        {"content": "Chương 2 nội dung.", "story_id": "story_01"},
    ]
    embeddings = provider.embed_chunks(chunks)
    
    assert len(embeddings) == 2
    assert len(embeddings[0]) == 384
