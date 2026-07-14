"""Retriever module -- public interface.

Per docs/workflow/retriever/step2-implementation-plan.md, exposes the
Retriever class defined by the approved contract.
"""

from __future__ import annotations

from app.retriever.retriever import Retriever

__all__ = [
    "Retriever",
]
