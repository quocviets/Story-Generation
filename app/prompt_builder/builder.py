"""Prompt Builder -- business module assembling the Final Prompt string from inputs.

Uses native Python string formatting and template files to combine story state,
planning results, and retrieved context.
"""

from __future__ import annotations

from pathlib import Path
from string import Template

from app.core import PROMPTS_DIR


def _format_characters(characters_list: list[dict] | None) -> str:
    """Format character profiles into a markdown bulleted list."""
    if not characters_list:
        return "Không có thông tin nhân vật."

    lines = []
    for char in characters_list:
        name = char.get("name", "Vô danh")
        role = char.get("role", "Chưa rõ")
        desc = char.get("description", "Không có mô tả.")
        lines.append(f"- {name} ({role}): {desc}")
    return "\n".join(lines)


def _format_retrieved_context(context_list: list[dict] | None) -> str:
    """Format retrieved context blocks (RAG results) with source metadata."""
    if not context_list:
        return "Không có thông tin bối cảnh bổ sung."

    lines = []
    for i, ctx in enumerate(context_list, 1):
        content = ctx.get("content", "").strip()
        source = ctx.get("source", "Không rõ nguồn")
        if content:
            lines.append(f"[Đoạn {i} - Nguồn: {source}]\n{content}")
    return "\n\n".join(lines)


def build_prompt(
    user_request: str,
    story_state: dict | None = None,
    planning_result: str | None = None,
    retrieved_context: list[dict] | None = None,
    template_name: str = "user_prompt_template.txt",
) -> str:
    """Build the final prompt string by loading templates and formatting inputs.

    Synchronous pure function. Loads system_prompt.txt (if present) and
    interpolates the user template with story title, description, characters,
    planning details, and user instructions.
    """
    if not user_request or not user_request.strip():
        raise ValueError("user_request cannot be empty.")

    if story_state is None:
        story_state = {}

    story_title = story_state.get("title", "Chưa rõ")
    story_description = story_state.get("description", "Chưa rõ")
    characters_list = story_state.get("characters", [])

    # Format structured sub-sections
    characters_section = _format_characters(characters_list)
    rag_section = _format_retrieved_context(retrieved_context)
    planning_section = (
        planning_result.strip()
        if planning_result and planning_result.strip()
        else "Không có kế hoạch chi tiết cho chương này."
    )

    # 1. Load System Prompt (if exists)
    system_prompt_content = ""
    system_prompt_path = Path(PROMPTS_DIR) / "system_prompt.txt"
    if system_prompt_path.exists():
        try:
            system_prompt_content = system_prompt_path.read_text(encoding="utf-8").strip()
        except Exception as exc:
            raise IOError(f"Failed to read system prompt file: {exc}") from exc

    # 2. Load User Prompt Template
    template_path = Path(PROMPTS_DIR) / template_name
    if not template_path.exists():
        raise FileNotFoundError(f"Template file '{template_name}' not found under prompts directory.")

    try:
        template_content = template_path.read_text(encoding="utf-8")
    except Exception as exc:
        raise IOError(f"Failed to read user prompt template '{template_name}': {exc}") from exc

    # 3. Substitute values in User Prompt Template
    template = Template(template_content)
    user_prompt_formatted = template.safe_substitute(
        story_title=story_title,
        story_description=story_description,
        characters_section=characters_section,
        rag_section=rag_section,
        planning_section=planning_section,
        user_request=user_request.strip(),
    )

    # 4. Concatenate System and User Prompts
    if system_prompt_content:
        return f"{system_prompt_content}\n\n{user_prompt_formatted}"
    return user_prompt_formatted
