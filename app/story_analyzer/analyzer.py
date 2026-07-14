"""Story Analyzer module -- parses raw chapter text into structured updates.

Per docs/workflow/story-analyzer/step1-contract.md:
- Prompts LLM to parse raw text and return structured JSON.
- Validates the inputs and parsed outputs.
- Cleans potential markdown blocks from LLM responses before JSON parsing.
- Decoupled from specific LLM configurations using dependency injection.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from string import Template
from typing import Any

from app.core import PROMPTS_DIR


class StoryAnalyzer:
    """Async story analyzer that extracts structured facts from chapter text."""

    def __init__(self, llm_client: Any = None) -> None:
        """Initialize StoryAnalyzer.

        Args:
            llm_client: An object or module exposing an async `generate_completion(prompt: str) -> str` method.
        """
        self.llm_client = llm_client

    async def analyze_chapter(
        self,
        generated_chapter: str,
        story_state: dict[str, Any],
        provider: str | None = None,
        model: str | None = None,
    ) -> dict[str, Any]:
        """Analyze raw chapter text and return a structured story update dict.

        Args:
            generated_chapter: The raw text of the generated chapter.
            story_state: The current canonical story state.
            provider: Optional override for the LLM provider.
            model: Optional override for the LLM model.

        Returns:
            A structured story_update dict.

        Raises:
            ValueError: If inputs are invalid or missing required schemas.
            RuntimeError: If LLM client fails or output cannot be parsed.
        """
        # --- 1. Validate Inputs ---
        if not generated_chapter or not generated_chapter.strip():
            raise ValueError("generated_chapter cannot be empty or only whitespace.")

        if not story_state:
            raise ValueError("story_state cannot be empty.")

        # --- 2. Build Prompt ---
        prompt = self._build_prompt(generated_chapter, story_state)

        # --- 3. Call LLM Client ---
        if self.llm_client is None:
            # Fallback to the project's default client function
            from app.writer.client import generate_completion
            if provider is not None or model is not None:
                completion = await generate_completion(prompt, provider, model)
            else:
                completion = await generate_completion(prompt)
        elif hasattr(self.llm_client, "generate_completion"):
            try:
                completion = await self.llm_client.generate_completion(prompt, provider=provider, model=model)
            except TypeError:
                completion = await self.llm_client.generate_completion(prompt)
        else:
            try:
                completion = await self.llm_client(prompt, provider=provider, model=model)
            except TypeError:
                completion = await self.llm_client(prompt)

        # --- 4. Parse & Clean Response ---
        story_update = self._parse_response(completion)

        return story_update

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _build_prompt(
        self,
        generated_chapter: str,
        story_state: dict[str, Any],
    ) -> str:
        """Load and fill the prompt template."""
        template_path = Path(PROMPTS_DIR) / "analyzer_prompt_template.txt"
        if not template_path.exists():
            raise FileNotFoundError(f"Analyzer prompt template not found at: {template_path}")

        with open(template_path, "r", encoding="utf-8") as f:
            template_content = f.read()

        current_chapter = story_state.get("current_chapter", 0)
        next_chapter = current_chapter + 1

        template = Template(template_content)
        return template.substitute(
            story_state=json.dumps(story_state, ensure_ascii=False, indent=2),
            generated_chapter=generated_chapter,
            next_chapter_num=next_chapter,
        )

    def _parse_response(self, completion: str) -> dict[str, Any]:
        """Extract and parse JSON from the LLM completion text."""
        if not completion or not completion.strip():
            raise RuntimeError("LLM Client returned empty or invalid output.")

        # Clean markdown code blocks if present (e.g. ```json ... ```)
        cleaned = completion.strip()
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
        cleaned = cleaned.strip()

        try:
            parsed = json.loads(cleaned)
        except json.JSONDecodeError as exc:
            raise RuntimeError(f"Failed to parse LLM output as JSON. Raw completion: {completion}") from exc

        if not isinstance(parsed, dict):
            raise RuntimeError("LLM output is not a JSON object/dictionary.")

        # Standardize empty default dicts for output contract completeness
        standardized = {
            "characters": dict(parsed.get("characters", {})),
            "events": dict(parsed.get("events", {})),
            "metadata": dict(parsed.get("metadata", {})),
        }
        return standardized
