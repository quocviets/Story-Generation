# Story Analyzer — Step 2: Implementation Plan

Status: Approved

## 1. Files to Create

| File | Purpose |
|---|---|
| app/story_analyzer/__init__.py | Package marker, exposes `StoryAnalyzer`. |
| app/story_analyzer/analyzer.py | Business module: takes the chapter text and state, sends prompt to LLM client, parses response, and returns `story_update`. |
| prompts/analyzer_prompt_template.txt | System template instructing the LLM to extract structured facts and changes from chapter text as JSON. |
| tests/test_story_analyzer.py | Async unit tests using mocks to verify chapter parsing, JSON validation, and error propagation. |

## 2. Files to Modify

None.

## 3. Public Interface

```python
class StoryAnalyzer:
    def __init__(self, llm_client: Any) -> None:
        ...

    async def analyze_chapter(self, generated_chapter: str, story_state: dict) -> dict:
        """Analyze the raw chapter text, extract structured changes, and return a story update dict."""
        ...
```

## 4. Testing Plan

Verify:
- Empty/whitespace `generated_chapter` raises `ValueError`.
- Empty `story_state` raises `ValueError`.
- Prompt contains chapter text and story state context.
- Successfully parsed LLM JSON response returns a clean `story_update` dict.
- Malformed JSON output from LLM client raises a parsing error.
- Downstream LLM client exceptions propagate correctly.
