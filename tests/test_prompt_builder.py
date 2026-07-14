"""Unit tests for the Prompt Builder module."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.core import PROMPTS_DIR
from app.prompt_builder.builder import build_prompt


def test_build_prompt_success(tmp_path: Path) -> None:
    """Verify that build_prompt correctly substitutes all placeholders and prepends the system prompt if available."""
    # Create temp files for system prompt and user template
    temp_prompts_dir = tmp_path / "prompts"
    temp_prompts_dir.mkdir()

    system_prompt_file = temp_prompts_dir / "system_prompt.txt"
    system_prompt_file.write_text("SYSTEM: Bạn là nhà văn.", encoding="utf-8")

    user_template_file = temp_prompts_dir / "user_template.txt"
    user_template_content = (
        "TITLE: $story_title\n"
        "DESC: $story_description\n"
        "CHARS:\n$characters_section\n"
        "RAG:\n$rag_section\n"
        "PLAN: $planning_section\n"
        "REQ: $user_request"
    )
    user_template_file.write_text(user_template_content, encoding="utf-8")

    # Patch PROMPTS_DIR inside build_prompt
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr("app.prompt_builder.builder.PROMPTS_DIR", str(temp_prompts_dir))

        story_state = {
            "title": "Hành Trình Mới",
            "description": "Thế giới tu tiên giả.",
            "characters": [
                {"name": "Tiêu Viêm", "role": "Main", "description": "Sở hữu Dị Hỏa."},
                {"name": "Dược Lão", "role": "Mentor", "description": "Linh hồn trong nhẫn."},
            ],
        }
        retrieved_context = [
            {"content": "Tiêu gia ở Ô Thản thành.", "source": "Chương 1"},
            {"content": "Gia tộc đấu khí cực thịnh.", "source": "Chương 2"},
        ]
        planning_result = "Tập luyện đấu khí."
        user_request = "Viết tiếp đoạn gặp mặt Nạp Lan Yên Nhiên."

        prompt = build_prompt(
            user_request=user_request,
            story_state=story_state,
            planning_result=planning_result,
            retrieved_context=retrieved_context,
            template_name="user_template.txt",
        )

        # Assertions
        assert "SYSTEM: Bạn là nhà văn." in prompt
        assert "TITLE: Hành Trình Mới" in prompt
        assert "DESC: Thế giới tu tiên giả." in prompt
        assert "- Tiêu Viêm (Main): Sở hữu Dị Hỏa." in prompt
        assert "- Dược Lão (Mentor): Linh hồn trong nhẫn." in prompt
        assert "[Đoạn 1 - Nguồn: Chương 1]\nTiêu gia ở Ô Thản thành." in prompt
        assert "[Đoạn 2 - Nguồn: Chương 2]\nGia tộc đấu khí cực thịnh." in prompt
        assert "PLAN: Tập luyện đấu khí." in prompt
        assert "REQ: Viết tiếp đoạn gặp mặt Nạp Lan Yên Nhiên." in prompt


def test_build_prompt_empty_optional_fields(tmp_path: Path) -> None:
    """Verify that build_prompt handles missing or empty optional arguments gracefully."""
    temp_prompts_dir = tmp_path / "prompts"
    temp_prompts_dir.mkdir()

    user_template_file = temp_prompts_dir / "user_template.txt"
    user_template_content = (
        "TITLE: $story_title\n"
        "DESC: $story_description\n"
        "CHARS: $characters_section\n"
        "RAG: $rag_section\n"
        "PLAN: $planning_section\n"
        "REQ: $user_request"
    )
    user_template_file.write_text(user_template_content, encoding="utf-8")

    with pytest.MonkeyPatch.context() as mp:
        mp.setattr("app.prompt_builder.builder.PROMPTS_DIR", str(temp_prompts_dir))

        prompt = build_prompt(
            user_request="Viết tiếp truyện.",
            story_state=None,  # missing state
            planning_result=None,  # missing plan
            retrieved_context=None,  # missing context
            template_name="user_template.txt",
        )

        assert "TITLE: Chưa rõ" in prompt
        assert "DESC: Chưa rõ" in prompt
        assert "CHARS: Không có thông tin nhân vật." in prompt
        assert "RAG: Không có thông tin bối cảnh bổ sung." in prompt
        assert "PLAN: Không có kế hoạch chi tiết cho chương này." in prompt
        assert "REQ: Viết tiếp truyện." in prompt


def test_build_prompt_validation_error() -> None:
    """Verify that build_prompt raises ValueError if user_request is empty or whitespace."""
    with pytest.raises(ValueError, match="user_request cannot be empty"):
        build_prompt(user_request="")

    with pytest.raises(ValueError, match="user_request cannot be empty"):
        build_prompt(user_request="    ")


def test_build_prompt_file_not_found_error(tmp_path: Path) -> None:
    """Verify that FileNotFoundError is raised if the template file does not exist."""
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr("app.prompt_builder.builder.PROMPTS_DIR", str(tmp_path))
        with pytest.raises(FileNotFoundError, match="not found under prompts directory"):
            build_prompt(user_request="Viết truyện", template_name="nonexistent_template.txt")
