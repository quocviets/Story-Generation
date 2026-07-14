"""Unit tests for the Story Analyzer module."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import AsyncMock

import pytest

from app.story_analyzer.analyzer import StoryAnalyzer


# ---------------------------------------------------------------------------
# Fixtures / helpers
# ---------------------------------------------------------------------------

@pytest.fixture
def mock_prompts_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Fixture to create a temporary prompts folder and patch PROMPTS_DIR."""
    temp_prompts_dir = tmp_path / "prompts"
    temp_prompts_dir.mkdir()
    
    template_file = temp_prompts_dir / "analyzer_prompt_template.txt"
    template_content = (
        "State:\n$story_state\n"
        "Chapter:\n$generated_chapter\n"
        "Next:\n$next_chapter_num"
    )
    template_file.write_text(template_content, encoding="utf-8")
    
    monkeypatch.setattr("app.story_analyzer.analyzer.PROMPTS_DIR", str(temp_prompts_dir))
    return temp_prompts_dir


def _sample_story_state() -> dict:
    """Return a minimal story state for testing."""
    return {
        "current_chapter": 14,
        "title": "Đấu Phá Thương Khung",
        "characters": {
            "char_001": {"name": "Tiêu Viêm", "description": "Thiếu niên."},
        },
        "events": {
            "evt_001": {"status": "pending"},
        },
    }


# ---------------------------------------------------------------------------
# Validation tests
# ---------------------------------------------------------------------------

@pytest.mark.anyio
async def test_analyze_chapter_input_validation(mock_prompts_dir: Path) -> None:
    """Verify that analyze_chapter raises ValueError for invalid inputs."""
    analyzer = StoryAnalyzer(llm_client=AsyncMock())

    # Empty chapter text
    with pytest.raises(ValueError, match="generated_chapter cannot be empty"):
        await analyzer.analyze_chapter("", _sample_story_state())

    # Whitespace chapter text
    with pytest.raises(ValueError, match="generated_chapter cannot be empty"):
        await analyzer.analyze_chapter("   ", _sample_story_state())

    # Empty story state
    with pytest.raises(ValueError, match="story_state cannot be empty"):
        await analyzer.analyze_chapter("New chapter text.", {})


# ---------------------------------------------------------------------------
# Successful parsing tests
# ---------------------------------------------------------------------------

@pytest.mark.anyio
async def test_successful_analysis_returns_structured_update(mock_prompts_dir: Path) -> None:
    """A clean JSON output from the LLM should parse into the expected dict contract."""
    mock_llm = AsyncMock()
    mock_response = """{
        "characters": {
            "char_001": {
                "description": "Tiêu Viêm đã khôi phục lại thiên phú đấu khí."
            }
        },
        "events": {
            "evt_001": {
                "status": "completed"
            }
        },
        "metadata": {
            "current_chapter": 15
        }
    }"""
    mock_llm.generate_completion.return_value = mock_response

    analyzer = StoryAnalyzer(llm_client=mock_llm)
    result = await analyzer.analyze_chapter("Arthur đi qua rừng.", _sample_story_state())

    # Verify return structure matches output contract
    assert result["characters"]["char_001"]["description"] == "Tiêu Viêm đã khôi phục lại thiên phú đấu khí."
    assert result["events"]["evt_001"]["status"] == "completed"
    assert result["metadata"]["current_chapter"] == 15

    # Check dependency interaction
    mock_llm.generate_completion.assert_called_once()


@pytest.mark.anyio
async def test_successful_analysis_with_markdown_wrapping(mock_prompts_dir: Path) -> None:
    """LLM outputs wrapped inside markdown code blocks must be cleaned and parsed."""
    mock_llm = AsyncMock()
    mock_response = """```json
    {
        "characters": {
            "char_001": {
                "description": "Mới."
            }
        }
    }
    ```"""
    mock_llm.generate_completion.return_value = mock_response

    analyzer = StoryAnalyzer(llm_client=mock_llm)
    result = await analyzer.analyze_chapter("Tiêu Viêm đột phá.", _sample_story_state())

    assert result["characters"]["char_001"]["description"] == "Mới."


# ---------------------------------------------------------------------------
# Error handling and exception propagation tests
# ---------------------------------------------------------------------------

@pytest.mark.anyio
async def test_malformed_llm_json_raises_runtime_error(mock_prompts_dir: Path) -> None:
    """Verify that malformed JSON response from LLM raises a RuntimeError."""
    mock_llm = AsyncMock()
    mock_llm.generate_completion.return_value = "This is some conversational output instead of JSON."

    analyzer = StoryAnalyzer(llm_client=mock_llm)

    with pytest.raises(RuntimeError, match="Failed to parse LLM output as JSON"):
        await analyzer.analyze_chapter("Some chapter.", _sample_story_state())


@pytest.mark.anyio
async def test_empty_llm_response_raises_runtime_error(mock_prompts_dir: Path) -> None:
    """Verify that empty output from LLM raises a RuntimeError."""
    mock_llm = AsyncMock()
    mock_llm.generate_completion.return_value = "   "

    analyzer = StoryAnalyzer(llm_client=mock_llm)

    with pytest.raises(RuntimeError, match="LLM Client returned empty or invalid output"):
        await analyzer.analyze_chapter("Some chapter.", _sample_story_state())


@pytest.mark.anyio
async def test_llm_client_exception_propagates(mock_prompts_dir: Path) -> None:
    """Verify that exceptions raised by the LLM client bubble up directly."""
    mock_llm = AsyncMock()
    mock_llm.generate_completion.side_effect = ConnectionError("Vilao API endpoint timeout")

    analyzer = StoryAnalyzer(llm_client=mock_llm)

    with pytest.raises(ConnectionError, match="Vilao API endpoint timeout"):
        await analyzer.analyze_chapter("Some chapter.", _sample_story_state())
