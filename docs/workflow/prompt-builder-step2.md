# Prompt Builder — Step 2: Implementation Plan

Status: Approved

## 1. Files to Create

| File | Purpose |
|---|---|
| app/prompt_builder/__init__.py | Package marker, exposes `build_prompt`. |
| app/prompt_builder/builder.py | The business module: loads templates dynamically from disk, formats the inputs, and outputs the final prompt string. |
| prompts/user_prompt_template.txt | Text template defining how the planning results, retrieved contexts, and user requests are structured for the LLM. |
| tests/test_prompt_builder.py | Synchronous unit tests verifying the formatting correctness, template loading, and empty list handling. |

## 2. Files to Modify

None.

## 3. Public Interface

A single synchronous function:
`build_prompt(user_request: str, story_state: dict, planning_result: str, retrieved_context: list[dict]) -> str`

## 4. Testing Plan

Verify:
- Successful prompt composition with full arguments.
- Dynamic template loading from file path.
- Proper formatting of RAG list when empty or populated.
- Proper formatting of character list when empty or populated.
- Graceful handling of missing template files (raises `FileNotFoundError`).
