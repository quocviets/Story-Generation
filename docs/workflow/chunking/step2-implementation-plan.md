# Chunking — Step 2: Implementation Plan

Status: Approved

## 1. Files to Create

| File | Purpose |
|---|---|
| app/chunking/__init__.py | Package marker, exposes `chunk_story`. |
| app/chunking/story_chunking.py | Implementation of directory parsing, heading extraction, recursive text splitting, and structured dict generation. |

## 2. Files to Modify

None.

## 3. Public Interface

```python
def chunk_story(story_dir: Path | str, chunk_size: int = 1000, overlap: int = 100) -> list[dict]:
    """Read a story directory and return recursive character text split chunks."""
    ...
```

## 4. Testing Plan

Verify:
- Passes all 8 assertions in the pre-existing test suite `tests/test_story_chunking.py`.
- Statistics logging format includes exactly: "Story ID", "Found X chapters.", "Chapter: Y", "Chunks:", "Total Chunks: Z".
