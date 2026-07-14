# Vector Database Module

MVP vector database module for the AI Story Generation Platform.

## Scope

Current scope:

- Story markdown chunking
- SentenceTransformer embeddings
- ChromaDB storage and semantic search
- Retrieval service

PostgreSQL and Redis are intentionally out of scope for this stage.

## Architecture

```text
Story
  -> Story Chunking
  -> Embedding
  -> VectorStore (ChromaDB)
  -> Retriever
  -> Top-K Context
```

## Story Input

Expected story directory format:

```text
Data/stories/story_001/
  chapter_001.md
  chapter_002.md
```

## Usage

```python
from pathlib import Path

from Vector_database.Chunking.story_chunking import chunk_story
from Vector_database.Search.retriever import Retriever
from Vector_database.vector_store import VectorStore

story_dir = Path("Vector_database/Data/stories/story_001")

chunks = chunk_story(story_dir, chunk_size=1000, overlap=100)

vector_store = VectorStore(
    persist_directory=Path("Vector_database/Data/chroma")
)
vector_store.add_documents(chunks)

retriever = Retriever(vector_store)
results = retriever.retrieve("What does the protagonist remember?", top_k=5)
```

## Modules

- `Chunking/story_chunking.py`: reads chapter markdown files and returns story chunks.
- `Chunking/embedding.py`: creates embeddings with `all-MiniLM-L6-v2`.
- `vector_store.py`: stores, searches, deletes, and updates chunks through ChromaDB.
- `Search/retriever.py`: retrieval service that calls `VectorStore.search()`.
