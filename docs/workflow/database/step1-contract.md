# Database — Step 1: Module Contract

Status: Approved

## Responsibility

Manages PostgreSQL connection, registers the pgvector handler, ensures the table exists, and handles insertions/queries of story text chunks and their embeddings.

## Inputs / Public API

```python
class VectorStore:
    def __init__(self) -> None:
        """Establish connection and ensure story_memory table exists."""
        ...

    def count(self) -> int:
        """Return the number of documents/chunks in the store."""
        ...

    def add_documents(self, chunks: list[dict], embeddings: list[list[float]]) -> None:
        """Insert or update chunks and their embeddings into PostgreSQL."""
        ...

    def search(self, query_embedding: list[float], top_k: int = 5) -> list[dict]:
        """Perform cosine distance similarity search using pgvector (<=> operator)."""
        ...

    def delete_story(self, story_id: str) -> None:
        """Delete all chunks belonging to the given story_id."""
        ...

    def reset(self) -> None:
        """Drop/recreate or truncate the table."""
        ...
```

## Must NOT

- Must NOT chunk text.
- Must NOT call SentenceTransformer models directly to embed queries (Embedding module responsibility).

## Errors

- Propagate connection/SQL errors from psycopg.
