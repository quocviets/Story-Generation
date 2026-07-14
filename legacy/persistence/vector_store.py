from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, TypedDict


logger = logging.getLogger(__name__)


class VectorSearchResult(TypedDict):
    """A document returned from ChromaDB vector search."""

    id: str
    content: str
    metadata: dict[str, Any]
    distance: float


SearchResult = VectorSearchResult
StoryChunk = dict[str, Any]


class VectorStore:
    """ChromaDB vector store for story memory documents."""

    COLLECTION_NAME = "story_memory"

    def __init__(
        self,
        persist_directory: str | Path | None = None,
        collection_name: str = COLLECTION_NAME,
    ) -> None:
        self.persist_directory = self._resolve_persist_directory(persist_directory)
        self.collection_name = collection_name

        import chromadb

        logger.info("Connecting to ChromaDB...")
        self.client = chromadb.PersistentClient(path=str(self.persist_directory))
        self.collection = self.client.get_or_create_collection(name=collection_name)
        logger.info("Collection : %s", collection_name)

    def add_documents(
        self,
        chunks: list[StoryChunk],
        embeddings: list[list[float]],
    ) -> None:
        """Store chunks and their embeddings in ChromaDB."""
        self._validate_documents(chunks, embeddings)

        self.collection.upsert(
            ids=[self._document_id(chunk) for chunk in chunks],
            documents=[chunk["content"] for chunk in chunks],
            embeddings=embeddings,
            metadatas=[self._metadata(chunk) for chunk in chunks],
        )

        logger.info("Added Documents : %s", len(chunks))
        logger.info("Collection Count : %s", self.count())

    def search(
        self,
        query_embedding: list[float],
        top_k: int = 5,
    ) -> list[VectorSearchResult]:
        """Search the vector store with a precomputed query embedding."""
        if top_k <= 0:
            raise ValueError("top_k must be greater than 0.")
        if not query_embedding:
            raise ValueError("query_embedding must not be empty.")

        result = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            include=["documents", "metadatas", "distances"],
        )
        return self._format_search_results(result)

    def delete_story(self, story_id: str) -> None:
        """Delete all documents that belong to one story."""
        if not story_id:
            raise ValueError("story_id must not be empty.")

        self.collection.delete(where={"story_id": story_id})
        logger.info("Deleted Story : %s", story_id)
        logger.info("Collection Count : %s", self.count())

    def count(self) -> int:
        """Return the number of documents in the collection."""
        return self.collection.count()

    def reset(self) -> None:
        """Delete and recreate the collection for testing."""
        try:
            self.client.delete_collection(name=self.collection_name)
        except ValueError:
            pass

        self.collection = self.client.get_or_create_collection(name=self.collection_name)
        logger.info("Collection Reset : %s", self.collection_name)
        logger.info("Collection Count : %s", self.count())

    def _resolve_persist_directory(self, persist_directory: str | Path | None) -> Path:
        """Resolve the ChromaDB persistence directory."""
        if persist_directory is not None:
            return Path(persist_directory)
        return Path(__file__).resolve().parents[2] / "data" / "memory" / "chroma_db"

    def _validate_documents(
        self,
        chunks: list[StoryChunk],
        embeddings: list[list[float]],
    ) -> None:
        """Validate document and embedding input before storage."""
        if not chunks:
            raise ValueError("chunks must not be empty.")
        if not embeddings:
            raise ValueError("embeddings must not be empty.")
        if len(chunks) != len(embeddings):
            raise ValueError("chunks and embeddings must have the same length.")

    def _document_id(self, chunk: StoryChunk) -> str:
        """Build the ChromaDB document id for one chunk."""
        return f"{chunk['story_id']}_{chunk['chapter']}_{chunk['chunk_id']}"

    def _metadata(self, chunk: StoryChunk) -> dict[str, str | int]:
        """Build metadata stored with one ChromaDB document."""
        return {
            "story_id": chunk["story_id"],
            "chapter": chunk["chapter"],
            "chunk_id": chunk["chunk_id"],
            "title": chunk["title"],
            "source": chunk["source"],
        }

    def _format_search_results(self, result: dict[str, Any]) -> list[VectorSearchResult]:
        """Convert ChromaDB query output into application-level results."""
        ids = result.get("ids", [[]])[0]
        documents = result.get("documents", [[]])[0]
        metadatas = result.get("metadatas", [[]])[0]
        distances = result.get("distances", [[]])[0]

        return [
            {
                "id": document_id,
                "content": document,
                "metadata": metadata,
                "distance": float(distance),
            }
            for document_id, document, metadata, distance in zip(
                ids,
                documents,
                metadatas,
                distances,
            )
        ]
