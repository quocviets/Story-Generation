from __future__ import annotations

import logging
import os
import sys
from pathlib import Path
from typing import Any


QUERY = "Ba người xuyên không"
TOP_K = 3


def configure_environment() -> None:
    """Configure runtime paths, logging, and console encoding."""
    root_dir = Path(__file__).resolve().parent
    project_dir = root_dir / "Vector_database"

    if str(project_dir) not in sys.path:
        sys.path.insert(0, str(project_dir))

    os.chdir(project_dir)
    os.environ["HF_HUB_DISABLE_PROGRESS_BARS"] = "1"

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stdout)
    for logger_name in ("httpx", "huggingface_hub", "sentence_transformers", "transformers"):
        logging.getLogger(logger_name).setLevel(logging.ERROR)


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

    from Chunking.embedding import SentenceTransformerEmbedding
    from Chunking.story_chunking import chunk_story
    from Retrieval.retriever import Retriever
    from vector_store import VectorStore

    story_dir = Path("Data") / "stories" / "Story_001"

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
