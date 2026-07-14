"""Unit tests for the VectorStore database client module."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from app.database.vector_store import VectorStore


@pytest.fixture
def mock_db():
    """Mock psycopg connection and register_vector helper."""
    with patch("app.database.vector_store.psycopg.connect") as mock_connect, \
         patch("app.database.vector_store.register_vector") as mock_register:
        
        mock_conn = MagicMock()
        mock_connect.return_value = mock_conn
        
        # Mock cursor context manager
        mock_cursor = MagicMock()
        mock_conn.cursor.return_value.__enter__.return_value = mock_cursor
        
        yield {
            "connect": mock_connect,
            "register": mock_register,
            "conn": mock_conn,
            "cursor": mock_cursor,
        }


def test_vector_store_creation_runs_migrations(mock_db) -> None:
    """Verify that VectorStore creation connects to PostgreSQL and runs DDL setup."""
    store = VectorStore()
    
    mock_db["connect"].assert_called_once()
    mock_db["register"].assert_called_once_with(mock_db["conn"])
    
    # Ensure extension and table queries were executed
    calls = mock_db["cursor"].execute.call_args_list
    assert any("CREATE EXTENSION" in call_args[0][0] for call_args in calls)
    assert any("CREATE TABLE" in call_args[0][0] for call_args in calls)


def test_count_returns_number_of_rows(mock_db) -> None:
    """Verify that count queries select from table and return the count."""
    mock_db["cursor"].fetchone.return_value = (42,)
    
    store = VectorStore()
    cnt = store.count()
    
    assert cnt == 42
    mock_db["cursor"].execute.assert_called_with("SELECT COUNT(*) FROM story_memory;")


def test_add_documents_runs_upsert(mock_db) -> None:
    """Verify that add_documents inserts each document embedding."""
    store = VectorStore()
    
    chunks = [
        {"story_id": "story_01", "chapter": 1, "chunk_id": 5, "content": "Nội dung.", "title": "C1", "source": "f.md"}
    ]
    embeddings = [[0.1, 0.2, 0.3]]
    
    store.add_documents(chunks, embeddings)
    
    # Verify execute was called with INSERT query and correct tuple parameters
    last_call_args = mock_db["cursor"].execute.call_args[0]
    assert "INSERT INTO story_memory" in last_call_args[0]
    assert last_call_args[1][0] == "story_01_1_5"  # doc_id
    assert last_call_args[1][1] == "story_01"       # story_id
    assert last_call_args[1][7] == [0.1, 0.2, 0.3]  # embedding


def test_add_documents_validation_error(mock_db) -> None:
    """Verify that add_documents raises ValueError if lengths do not match."""
    store = VectorStore()
    
    with pytest.raises(ValueError, match="chunks and embeddings must have the same length"):
        store.add_documents([{"story_id": "s1"}], [])


def test_search_performs_cosine_distance_query(mock_db) -> None:
    """Verify that search runs the <=> operator and maps results correctly."""
    mock_db["cursor"].fetchall.return_value = [
        ("doc_1", "story_01", 1, 5, "Title", "f.md", "Content.", 0.25)
    ]
    
    store = VectorStore()
    results = store.search([0.1, 0.2], top_k=3)
    
    assert len(results) == 1
    assert results[0]["id"] == "doc_1"
    assert results[0]["content"] == "Content."
    assert results[0]["metadata"]["story_id"] == "story_01"
    assert results[0]["distance"] == 0.25
    
    # Verify SQL query checks
    last_call_args = mock_db["cursor"].execute.call_args[0]
    assert "<=>" in last_call_args[0]
    assert last_call_args[1] == ([0.1, 0.2], 3)


def test_delete_story_success(mock_db) -> None:
    """Verify that delete_story deletes records matching story_id."""
    store = VectorStore()
    store.delete_story("story_01")
    
    mock_db["cursor"].execute.assert_called_with("DELETE FROM story_memory WHERE story_id = %s;", ("story_01",))


def test_reset_truncates_table(mock_db) -> None:
    """Verify that reset truncates the story_memory table."""
    store = VectorStore()
    store.reset()
    
    mock_db["cursor"].execute.assert_called_with("TRUNCATE TABLE story_memory;")
