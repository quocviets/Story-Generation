"""Planner module -- public interface.

Per docs/workflow/planner/step2-implementation-plan.md, exposes the
Planner class defined by the approved contract.
"""

from __future__ import annotations

from app.planner.planner import Planner

__all__ = [
    "Planner",
]
