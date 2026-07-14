from __future__ import annotations

import logging
from pathlib import Path

import pytest

from app.chunking.story_chunking import chunk_story


REQUIRED_KEYS = {
    "story_id",
    "chapter",
    "chunk_id",
    "title",
    "source",
    "content",
}


def _create_story(tmp_path: Path, content: str, story_id: str = "story_001") -> Path:
    """Create a temporary story directory with one chapter."""
    story_dir = tmp_path / story_id
    story_dir.mkdir()
    (story_dir / "chapter_001.md").write_text(content, encoding="utf-8")
    return story_dir


def _has_shared_content(first: str, second: str, min_length: int = 8) -> bool:
    """Return True when two adjacent chunks share meaningful text."""
    words = first.split()
    for start in range(len(words)):
        for end in range(len(words), start, -1):
            candidate = " ".join(words[start:end])
            if len(candidate) < min_length:
                break
            if candidate in second:
                return True
    return False


def test_story_is_read_successfully(tmp_path: Path) -> None:
    """Story chunking should return chunks for a valid chapter."""
    story_dir = _create_story(tmp_path, "Chapter text. " * 20)

    chunks = chunk_story(story_dir, chunk_size=80, overlap=20)

    assert len(chunks) > 0


def test_each_chunk_has_required_metadata(tmp_path: Path) -> None:
    """Each chunk should contain all required metadata fields."""
    story_dir = _create_story(
        tmp_path,
        "The first chapter begins beside the river. " * 10,
    )

    chunks = chunk_story(story_dir, chunk_size=90, overlap=20)

    assert all(REQUIRED_KEYS.issubset(chunk) for chunk in chunks)


def test_chunk_content_is_not_empty(tmp_path: Path) -> None:
    """Chunk content should never be empty."""
    story_dir = _create_story(
        tmp_path,
        "A bright city opened its gates. " * 20,
    )

    chunks = chunk_story(story_dir, chunk_size=90, overlap=20)

    assert all(chunk["content"].strip() for chunk in chunks)


def test_chapter_number_matches_file_name(tmp_path: Path) -> None:
    """chapter_001.md should produce chapter metadata equal to 1."""
    story_dir = _create_story(
        tmp_path,
        "The chapter number comes from the file name. " * 10,
    )

    chunks = chunk_story(story_dir, chunk_size=100, overlap=20)

    assert all(chunk["chapter"] == 1 for chunk in chunks)


def test_chunk_id_starts_from_one(tmp_path: Path) -> None:
    """Chunk ids should start from 1 for each chapter."""
    story_dir = _create_story(
        tmp_path,
        "Chunk ids should be stable and readable. " * 20,
    )

    chunks = chunk_story(story_dir, chunk_size=90, overlap=20)

    assert chunks[0]["chunk_id"] == 1


def test_overlap_works_for_adjacent_chunks(tmp_path: Path) -> None:
    """Two adjacent chunks should share content when overlap is configured."""
    story_dir = _create_story(
        tmp_path,
        "alpha beta gamma delta epsilon zeta eta theta iota kappa lambda. " * 8,
    )

    chunks = chunk_story(story_dir, chunk_size=80, overlap=25)

    assert len(chunks) > 1
    assert all(
        _has_shared_content(current["content"], following["content"])
        for current, following in zip(chunks, chunks[1:])
    )


def test_chunks_do_not_cut_words_with_recursive_splitter(tmp_path: Path) -> None:
    """Chunking should rely on RecursiveCharacterTextSplitter boundaries."""
    story_dir = _create_story(
        tmp_path,
        (
            "Nhan vat buoc vao thanh pho voi cam giac binh yen. "
            "Anh sang phu len nhung con duong rong mo. "
        )
        * 8,
    )

    chunks = chunk_story(story_dir, chunk_size=90, overlap=20)
    contents = [chunk["content"] for chunk in chunks]

    assert all("thanhpho" not in content for content in contents)
    assert all(not content.startswith("am giac") for content in contents)
    assert all(not content[0].isspace() and not content[-1].isspace() for content in contents)


def test_chunking_logs_statistics(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    """Chunking should log story, chapter, and chunk statistics."""
    story_dir = _create_story(
        tmp_path,
        "The archive remembered every promise. " * 12,
    )

    with caplog.at_level(logging.INFO):
        chunks = chunk_story(story_dir, chunk_size=120, overlap=20)

    log_text = caplog.text
    assert "Story ID: story_001" in log_text
    assert "Found 1 chapters." in log_text
    assert "Chapter: 1" in log_text
    assert "Chunks:" in log_text
    assert f"Total Chunks: {len(chunks)}" in log_text
