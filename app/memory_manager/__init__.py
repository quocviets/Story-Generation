"""Memory Manager module -- public interface.

Per docs/workflow/memory-manager/step2-implementation-plan.md, exposes the
MemoryManager class defined by the approved contract.
"""

from __future__ import annotations

from app.memory_manager.manager import MemoryManager

__all__ = [
    "MemoryManager",
]
