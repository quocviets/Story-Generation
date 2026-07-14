# Retriever — Step 1: Module Contract

Status: Approved

## Responsibility

Retriever is responsible for performing semantic context search. It converts the text query into a vector representation using an embedding provider, and queries the vector database using a vector store client to retrieve the top K relevant text chunks.

## Inputs

- `query` (str): Search term or query phrase.
- `top_k` (int, default=5): Number of top results to retrieve.

## Outputs

- `results` (list of dicts): List of retrieved chunks. Each dictionary must contain:
  - `id` (str): Unique document identifier.
  - `content` (str): Text content of the chunk.
  - `metadata` (dict): Siêu dữ liệu đi kèm (`story_id`, `chapter`, `chunk_id`, `title`, `source`).
  - `distance` (float): Distance score showing similarity degree.

## Depends On

- **Embedding Provider**: Exposing `embed_query(text: str) -> list[float]`.
- **VectorStore**: Exposing `search(query_embedding: list[float], top_k: int) -> list[dict]`.

## Must NOT

- Must NOT generate prompts (Prompt Builder responsibility).
- Must NOT update memory or story state (Memory Manager responsibility).
- Must NOT write to or modify the database (Persistence Layer responsibility).
- Must NOT hold internal state (it must be stateless).

## Errors

- Raise `ValueError` if `query` is empty or only whitespace.
- Raise `ValueError` if `top_k` is less than or equal to 0.
- Propagate errors raised by downstream dependencies (Embedding Provider or VectorStore).
