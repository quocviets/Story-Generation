"""LLM Writer module -- public interface.

Per docs/workflow/llm-writer/step2-implementation-plan.md, exposes only the
single async entry point defined by the approved contract.
"""

from __future__ import annotations

from app.writer.writer import DraftChapterError, generate_draft_chapter

__all__ = [
    "DraftChapterError",
    "generate_draft_chapter",
]
