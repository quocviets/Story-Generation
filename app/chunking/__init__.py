"""Chunking module -- public interface.

Per docs/workflow/chunking/step2-implementation-plan.md, exposes the
chunk_story function defined by the approved contract.
"""

from __future__ import annotations

from app.chunking.story_chunking import chunk_story

__all__ = [
    "chunk_story",
]
