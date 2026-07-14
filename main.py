from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from app.core import DATA_DIR, QUERY, TOP_K, configure_environment
from app.chunking.story_chunking import chunk_story
from app.database.vector_store import VectorStore
from app.embedding.embedding import SentenceTransformerEmbedding
from app.retriever.retriever import Retriever


def print_results(query: str, results: list[dict[str, Any]]) -> None:
    """Print retrieved story chunks."""
    print("=" * 70)
    print("Query")
    print()
    print(query)
    print()
    print("=" * 70)

    for index, result in enumerate(results, start=1):
        metadata = result.get("metadata", {})

        print()
        print(f"Top {index}")
        print()
        print(f"Distance : {result.get('distance')}")
        print()
        print(f"Story ID : {metadata.get('story_id')}")
        print()
        print(f"Chapter : {metadata.get('chapter')}")
        print()
        print(f"Chunk : {metadata.get('chunk_id')}")
        print()
        print("Content")
        print()
        print(result.get("content", ""))
        print()
        print("-" * 70)


def main() -> None:
    """Run the complete story retrieval pipeline."""
    configure_environment()

    story_dir = DATA_DIR / "stories" / "Story_001"

    embedding_provider = SentenceTransformerEmbedding()

    logging.info("Connecting ChromaDB...")
    store = VectorStore()

    collection_count = store.count()
    logging.info("Collection Count : %s", collection_count)

    if collection_count == 0:
        logging.info("Loading story...")
        chunks = chunk_story(story_dir)
        embeddings = embedding_provider.embed_chunks(chunks)
        store.add_documents(chunks, embeddings)
    else:
        logging.info("Collection already initialized.")
        logging.info("Skipping ingestion.")

    retriever = Retriever(
        embedding_provider,
        store,
    )
    results = retriever.retrieve(
        query=QUERY,
        top_k=TOP_K,
    )

    print_results(QUERY, results)


if __name__ == "__main__":
    main()
