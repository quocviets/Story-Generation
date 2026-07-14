"""LLM Writer -- business module producing a Draft Chapter from a Final Prompt.

Per docs/workflow/llm-writer/step1-contract.md:
- Accepts a Final Prompt as an opaque input.
- Calls the LLM Client (app.writer.client) to generate output.
- Returns a Draft Chapter, or reports failure explicitly.
- Must NOT plan, retrieve, build prompts, analyze output, or persist anything.
- Must NOT retry automatically.

Contains no provider-specific HTTP logic; that belongs to client.py.
"""

from __future__ import annotations

from app.writer.client import LLMClientError, generate_completion


class DraftChapterError(Exception):
    """Raised when a Draft Chapter cannot be produced from the Final Prompt."""


async def generate_draft_chapter(
    final_prompt: str,
    provider: str | None = None,
    model: str | None = None,
) -> str:
    """Generate a Draft Chapter from `final_prompt`.

    Calls the LLM Client exactly once. Any client failure is wrapped and
    reported as DraftChapterError; empty or otherwise invalid output is also
    reported as DraftChapterError rather than returned as a Draft Chapter.
    No automatic retry -- exactly one call attempt per invocation, per the
    approved Retry Policy.
    """
    try:
        if provider is not None or model is not None:
            completion = await generate_completion(final_prompt, provider, model)
        else:
            completion = await generate_completion(final_prompt)
    except LLMClientError as exc:
        raise DraftChapterError(f"LLM Client failed to generate a Draft Chapter: {exc}") from exc

    if not isinstance(completion, str) or not completion.strip():
        raise DraftChapterError("LLM Client returned empty or invalid output.")

    return completion