"""Unit tests for app.writer.writer -- LLM Writer contract behavior.

Per docs/workflow/llm-writer/step2-implementation-plan.md Section 6:
Tests verify contract behavior only, with app.writer.client mocked. No real
network calls in the default test run.

TODO: Implement once app.writer.writer and app.writer.client are implemented.
"""

from __future__ import annotations

from unittest.mock import AsyncMock, patch
import pytest

from app.writer.client import LLMClientError
from app.writer.writer import DraftChapterError, generate_draft_chapter


@pytest.mark.anyio
async def test_successful_generation_returns_draft_chapter() -> None:
    """A successful LLM Client call should return a valid Draft Chapter."""
    with patch("app.writer.writer.generate_completion", new_callable=AsyncMock) as mock_generate:
        mock_generate.return_value = "This is a generated chapter."
        result = await generate_draft_chapter("Write a chapter.")
        assert result == "This is a generated chapter."
        mock_generate.assert_called_once_with("Write a chapter.")


@pytest.mark.anyio
async def test_provider_failure_is_reported_explicitly() -> None:
    """A provider failure should be reported explicitly, not returned as a Draft Chapter."""
    with patch("app.writer.writer.generate_completion", new_callable=AsyncMock) as mock_generate:
        mock_generate.side_effect = LLMClientError("Connection timed out")
        with pytest.raises(DraftChapterError) as exc_info:
            await generate_draft_chapter("Write a chapter.")
        assert "LLM Client failed to generate a Draft Chapter" in str(exc_info.value)
        mock_generate.assert_called_once()


@pytest.mark.anyio
async def test_invalid_output_is_reported_explicitly() -> None:
    """Invalid or empty model output should be reported explicitly."""
    with patch("app.writer.writer.generate_completion", new_callable=AsyncMock) as mock_generate:
        # Test empty string
        mock_generate.return_value = ""
        with pytest.raises(DraftChapterError) as exc_info:
            await generate_draft_chapter("Write a chapter.")
        assert "empty or invalid output" in str(exc_info.value)

        # Test whitespace only
        mock_generate.return_value = "   "
        with pytest.raises(DraftChapterError):
            await generate_draft_chapter("Write a chapter.")

        # Test non-string output
        mock_generate.return_value = None
        with pytest.raises(DraftChapterError):
            await generate_draft_chapter("Write a chapter.")


@pytest.mark.anyio
async def test_no_automatic_retry_occurs() -> None:
    """Exactly one call attempt should happen per invocation, including on failure."""
    with patch("app.writer.writer.generate_completion", new_callable=AsyncMock) as mock_generate:
        mock_generate.side_effect = LLMClientError("API Error")
        with pytest.raises(DraftChapterError):
            await generate_draft_chapter("Write a chapter.")
        mock_generate.assert_called_once()
