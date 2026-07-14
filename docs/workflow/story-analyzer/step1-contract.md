# Story Analyzer — Step 1: Module Contract

Status: Approved

## Responsibility

Story Analyzer is responsible for taking a raw generated chapter text and the current story state, prompting an LLM client to parse the text into structured facts, and outputting a structured `story_update` dictionary containing changes to characters, events, milestones, and metadata.

## Inputs

- `generated_chapter` (str): The raw text of the generated chapter.
- `story_state` (dict): The current canonical story state.

## Outputs

- `story_update` (dict): The structured state modifications ready for Memory Manager. Formatted as:
  ```json
  {
      "characters": {
          "char_id": { "description": "New description details..." }
      },
      "events": {
          "event_id": { "status": "completed/pending" }
      },
      "metadata": {
          "title": "...",
          "current_chapter": 15
      }
  }
  ```

## Depends On

- **LLM Client**: An infrastructure abstraction exposing `async generate_completion(prompt: str) -> str`.

## Must NOT

- Must NOT generate chapter content or write drafts (LLM Writer responsibility).
- Must NOT update memory, PostgreSQL, Vector Store, or Cache directly (Memory Manager responsibility).
- Must NOT hold internal state.

## Errors

- Raise `ValueError` if `generated_chapter` is empty or only whitespace.
- Raise `ValueError` if `story_state` is empty or missing required schemas.
- Raise a custom/generic error if the LLM output is empty, malformed, or cannot be parsed into the expected JSON structure.
- Propagate exceptions raised by downstream LLM Client calls.
