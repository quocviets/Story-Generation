# Retriever — Step 2: Implementation Plan

Status: Approved

## 1. Files to Create

| File | Purpose |
|---|---|
| app/retriever/__init__.py | Package marker, exposes the `Retriever` class. |
| app/retriever/retriever.py | The business module: receives the query, calls the embedding provider to get vectors, queries the vector store, and returns normalized results. |
| tests/test_retriever.py | Synchronous unit tests using `unittest.mock` to verify inputs validation, downstream calls, output structure, and error propagation. |

## 2. Files to Modify

| File | Purpose |
|---|---|
| requirements.txt | Add dependencies: `psycopg[binary]` and `pgvector` for PostgreSQL pgvector implementation. |

## 3. Public Interface

A class with a constructor and retrieve method:

```python
class Retriever:
    def __init__(self, embedding_provider: Any, vector_store: Any) -> None:
        """Initialize Retriever with embedding provider and vector store dependencies."""
        ...

    def retrieve(self, query: str, top_k: int = 5) -> list[dict]:
        """Convert query text into embeddings, search vector store, and return top_k results.
        
        Args:
            query (str): The semantic search query.
            top_k (int, default=5): Number of top results to retrieve.
            
        Returns:
            list[dict]: List of search results, each containing:
                - id (str)
                - content (str)
                - metadata (dict with story_id, chapter, chunk_id, title, source)
                - distance (float)
        """
        ...
```

## 4. Testing Plan

Verify:
- `ValueError` is raised if `query` is empty or only whitespace.
- `ValueError` is raised if `top_k <= 0`.
- The retriever calls `embedding_provider.embed_query(query)` exactly once.
- The retriever calls `vector_store.search(query_embedding, top_k)` exactly once with the generated embedding.
- The return value matches the expected output list of dicts contract.
- Exceptions raised by `embedding_provider.embed_query` are propagated correctly.
- Exceptions raised by `vector_store.search` are propagated correctly.
