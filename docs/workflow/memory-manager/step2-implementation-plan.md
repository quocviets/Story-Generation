# Memory Manager — Step 2: Implementation Plan

Status: Approved

## 1. Files to Create

| File | Purpose |
|---|---|
| app/memory_manager/__init__.py | Package marker, exposes `MemoryManager`. |
| app/memory_manager/manager.py | The business module: validates and applies Story Updates to Story State, PostgreSQL, VectorStore, and CacheClient. |
| tests/test_memory_manager.py | Unit tests using mocks to verify state updates, validation checks, database transactions, and rollback behavior. |

## 2. Files to Modify

None.

## 3. Public Interface

```python
class MemoryManager:
    def __init__(
        self,
        persistence_gateway: Any,
        vector_store: Any,
        cache_client: Any,
        embedding_provider: Any
    ) -> None:
        ...

    def apply_story_update(self, story_update: dict, current_story_state: dict) -> dict:
        """Validate the story update, apply it to current_story_state, sync storage, and return the new state."""
        ...
```

## 4. Testing Plan

Verify:
- Invalid `story_update` raises `ValueError` (empty update, non-existent entity updates).
- Successful state updates are reflected in the returned state dictionary.
- If PostgreSQL write fails, database transaction is rolled back and error is propagated.
- If VectorStore or Caching write fails, PostgreSQL transaction is rolled back, and error is propagated.
- Successful updates trigger correct sequential dependency calls (Postgres -> Vector Database -> Cache Client).
