# Embedding — Step 1: Module Contract

Status: Approved

## Responsibility

Converts plain text queries, text lists, or chunk lists into numerical vector embeddings using a local SentenceTransformer model.

## Inputs / Public API

```python
class SentenceTransformerEmbedding:
    def __init__(self, model_name: str = "all-MiniLM-L6-v2") -> None:
        ...

    def embed_query(self, text: str) -> list[float]:
        """Generate a single 384-dimensional vector embedding for a query."""
        ...

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Generate a list of 384-dimensional vector embeddings for a list of strings."""
        ...

    def embed_chunks(self, chunks: list[dict]) -> list[list[float]]:
        """Generate a list of embeddings by extracting the 'content' key from a list of chunks."""
        ...
```

## Outputs

- A 384-dimensional list of floats (for a single query).
- A list of 384-dimensional lists of floats (for text/chunk batches).

## Must NOT

- Must NOT persist or query embeddings (Vector Store responsibility).
- Must NOT chunk text.

## Errors

- Raise `ValueError` if input query text is empty.
