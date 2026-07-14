# Planner — Step 2: Implementation Plan

Status: Approved

## 1. Files to Create

| File | Purpose |
|---|---|
| app/planner/__init__.py | Package marker, exposes `Planner`. |
| app/planner/planner.py | Business module: reads story state, selects event/milestone, builds chapter plan. |
| tests/test_planner.py | Unit tests with fixture story states. |

## 2. Files to Modify

None.

## 3. Public Interface

```python
class Planner:
    def plan(self, story_state: dict, user_instruction: str = "") -> dict:
        """Produce a Planning Result for the next chapter."""
        ...
```

## 4. Testing Plan

Verify:
- Empty `story_state` raises `ValueError`.
- Missing `events` key raises `ValueError`.
- Valid state returns a planning result with all required keys.
- When no eligible events exist, raises `ValueError`.
- User instruction is included in the planning result when provided.
