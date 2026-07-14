"""Story Analyzer module -- public interface.

Per docs/workflow/story-analyzer/step2-implementation-plan.md, exposes the
StoryAnalyzer class defined by the approved contract.
"""

from __future__ import annotations

from app.story_analyzer.analyzer import StoryAnalyzer

__all__ = [
    "StoryAnalyzer",
]
