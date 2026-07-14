"""Prompt Builder module packaging.

Exposes the build_prompt public interface.
"""

from __future__ import annotations

from app.prompt_builder.builder import build_prompt

__all__ = ["build_prompt"]
