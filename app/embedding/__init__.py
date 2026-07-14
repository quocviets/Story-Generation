"""Embedding module -- public interface.

Per docs/workflow/embedding/step2-implementation-plan.md, exposes the
SentenceTransformerEmbedding class defined by the approved contract.
"""

from __future__ import annotations

from app.embedding.embedding import SentenceTransformerEmbedding

__all__ = [
    "SentenceTransformerEmbedding",
]
