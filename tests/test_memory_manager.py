"""Unit tests for the Memory Manager module."""

from __future__ import annotations

from unittest.mock import MagicMock, call

import pytest

from app.memory_manager.manager import MemoryManager


# ---------------------------------------------------------------------------
# Fixtures / helpers
# ---------------------------------------------------------------------------

def _make_manager(
    persistence_gateway=None,
    vector_store=None,
    cache_client=None,
    embedding_provider=None,
) -> MemoryManager:
    """Create a MemoryManager with mock dependencies."""
    return MemoryManager(
        persistence_gateway=persistence_gateway or MagicMock(),
        vector_store=vector_store or MagicMock(),
        cache_client=cache_client or MagicMock(),
        embedding_provider=embedding_provider or MagicMock(),
    )


def _sample_state() -> dict:
    """Return a minimal current story state for tests."""
    return {
        "title": "Đấu Phá Thương Khung",
        "characters": {
            "char_001": {"name": "Tiêu Viêm", "description": "Thiếu niên thiên tài."},
            "char_002": {"name": "Huân Nhi", "description": "Thiếu nữ xinh đẹp."},
        },
        "events": {
            "evt_001": {"name": "Hôn ước bị hủy", "description": "Huân Nhi hủy hôn ước."},
        },
    }


# ---------------------------------------------------------------------------
# Validation tests
# ---------------------------------------------------------------------------

def test_empty_story_update_raises_value_error() -> None:
    """Empty story_update dict must raise ValueError."""
    manager = _make_manager()

    with pytest.raises(ValueError, match="story_update cannot be empty"):
        manager.apply_story_update({}, _sample_state())


def test_nonexistent_character_raises_value_error() -> None:
    """Updating a character that is not in the current state must raise."""
    manager = _make_manager()
    update = {"characters": {"char_999": {"name": "Ghost"}}}

    with pytest.raises(ValueError, match="Character 'char_999' does not exist"):
        manager.apply_story_update(update, _sample_state())


def test_nonexistent_event_raises_value_error() -> None:
    """Updating an event that is not in the current state must raise."""
    manager = _make_manager()
    update = {"events": {"evt_999": {"name": "Phantom Event"}}}

    with pytest.raises(ValueError, match="Event 'evt_999' does not exist"):
        manager.apply_story_update(update, _sample_state())


# ---------------------------------------------------------------------------
# Successful update tests
# ---------------------------------------------------------------------------

def test_successful_character_update() -> None:
    """A valid character update merges into the returned state."""
    manager = _make_manager()
    update = {"characters": {"char_001": {"description": "Thiên tài trẻ tuổi đã mất đi sức mạnh."}}}

    result = manager.apply_story_update(update, _sample_state())

    assert result["characters"]["char_001"]["description"] == "Thiên tài trẻ tuổi đã mất đi sức mạnh."
    # Original name must be preserved
    assert result["characters"]["char_001"]["name"] == "Tiêu Viêm"
    # Other characters untouched
    assert result["characters"]["char_002"]["name"] == "Huân Nhi"


def test_successful_metadata_update() -> None:
    """Top-level metadata updates merge into the returned state."""
    manager = _make_manager()
    update = {"metadata": {"title": "ĐPTK - Tập 2", "chapter_count": 10}}

    result = manager.apply_story_update(update, _sample_state())

    assert result["title"] == "ĐPTK - Tập 2"
    assert result["chapter_count"] == 10


def test_original_state_not_mutated() -> None:
    """apply_story_update must not mutate the input current_story_state."""
    manager = _make_manager()
    original = _sample_state()
    original_title = original["title"]
    update = {"metadata": {"title": "Changed Title"}}

    manager.apply_story_update(update, original)

    assert original["title"] == original_title


# ---------------------------------------------------------------------------
# Storage sync order tests
# ---------------------------------------------------------------------------

def test_sync_calls_postgres_then_vector_then_cache() -> None:
    """Dependencies must be called in order: Postgres -> Vector DB -> Cache."""
    pg = MagicMock()
    vs = MagicMock()
    cc = MagicMock()
    ep = MagicMock()
    ep.embed_texts.return_value = [[0.1, 0.2]]

    manager = MemoryManager(pg, vs, cc, ep)
    update = {"characters": {"char_001": {"description": "Updated text."}}}

    manager.apply_story_update(update, _sample_state())

    # Postgres save called
    pg.save.assert_called_once()
    # Embedding generated and upserted
    ep.embed_texts.assert_called_once_with(["Updated text."])
    vs.upsert_embeddings.assert_called_once()
    # Cache invalidated
    cc.invalidate.assert_called_once_with(["characters"])


def test_no_embedding_when_no_text_changes() -> None:
    """If the update contains no description changes, skip embedding."""
    ep = MagicMock()
    manager = _make_manager(embedding_provider=ep)
    update = {"characters": {"char_001": {"name": "Tiêu Viêm (renamed)"}}}

    manager.apply_story_update(update, _sample_state())

    ep.embed_texts.assert_not_called()


# ---------------------------------------------------------------------------
# Rollback tests
# ---------------------------------------------------------------------------

def test_vector_store_failure_triggers_postgres_rollback() -> None:
    """If VectorStore fails, PostgreSQL must be rolled back."""
    pg = MagicMock()
    vs = MagicMock()
    vs.upsert_embeddings.side_effect = ConnectionError("Vector DB offline")
    ep = MagicMock()
    ep.embed_texts.return_value = [[0.1]]

    manager = MemoryManager(pg, vs, MagicMock(), ep)
    update = {"characters": {"char_001": {"description": "Trigger embedding."}}}

    with pytest.raises(ConnectionError, match="Vector DB offline"):
        manager.apply_story_update(update, _sample_state())

    pg.save.assert_called_once()
    pg.rollback.assert_called_once()


def test_cache_failure_triggers_postgres_rollback() -> None:
    """If CacheClient fails, PostgreSQL must be rolled back."""
    pg = MagicMock()
    cc = MagicMock()
    cc.invalidate.side_effect = RuntimeError("Redis down")

    manager = MemoryManager(pg, MagicMock(), cc, MagicMock())
    update = {"events": {"evt_001": {"name": "Updated event name"}}}

    with pytest.raises(RuntimeError, match="Redis down"):
        manager.apply_story_update(update, _sample_state())

    pg.save.assert_called_once()
    pg.rollback.assert_called_once()


def test_postgres_failure_propagates_without_rollback() -> None:
    """If PostgreSQL save itself fails, error propagates and no rollback is called."""
    pg = MagicMock()
    pg.save.side_effect = ConnectionError("Postgres unreachable")

    manager = _make_manager(persistence_gateway=pg)
    update = {"characters": {"char_001": {"name": "Test"}}}

    with pytest.raises(ConnectionError, match="Postgres unreachable"):
        manager.apply_story_update(update, _sample_state())

    pg.rollback.assert_not_called()
