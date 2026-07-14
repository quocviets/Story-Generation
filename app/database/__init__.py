"""Database module -- public interface.

Per docs/workflow/database/step2-implementation-plan.md, exposes the
VectorStore class defined by the approved contract.
"""

from __future__ import annotations

from app.database.vector_store import VectorStore

__all__ = [
    "VectorStore",
]
