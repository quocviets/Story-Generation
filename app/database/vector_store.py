"""PostgreSQL vector store implementation -- wraps psycopg and pgvector.

Per docs/workflow/database/step1-contract.md:
- Connects to PostgreSQL using psycopg.
- Registers pgvector and ensures story_memory table exists.
- Exposes count, add_documents, search, delete_story, and reset.
"""

from __future__ import annotations

import os
from typing import Any

import psycopg
from pgvector.psycopg import register_vector


class VectorStore:
    """PostgreSQL pgvector storage client for story memories."""

    def __init__(self) -> None:
        """Establish connection and ensure story_memory table exists."""
        self.host = os.getenv("DB_HOST", "localhost")
        self.port = os.getenv("DB_PORT", "5432")
        self.dbname = os.getenv("DB_NAME", "moon")
        self.user = os.getenv("DB_USER", "postgres")
        self.password = os.getenv("DB_PASSWORD", "postgres")

        # Establish connection (autocommit=True makes migrations and DDL easy)
        self.conn = psycopg.connect(
            host=self.host,
            port=self.port,
            dbname=self.dbname,
            user=self.user,
            password=self.password,
            autocommit=True,
        )
        
        # 1. Ensure the vector extension is created in the database first
        with self.conn.cursor() as cur:
            cur.execute("CREATE EXTENSION IF NOT EXISTS vector;")
        
        # 2. Register pgvector handler now that the vector type exists
        register_vector(self.conn)
        
        # 3. Ensure the story_memory table is present
        self._ensure_table_exists()

    def _ensure_table_exists(self) -> None:
        """Execute DDL migrations to verify extension and table schemas."""
        with self.conn.cursor() as cur:
            cur.execute("CREATE EXTENSION IF NOT EXISTS vector;")
            cur.execute("""
                CREATE TABLE IF NOT EXISTS story_memory (
                    id VARCHAR(255) PRIMARY KEY,
                    story_id VARCHAR(255),
                    chapter INTEGER,
                    chunk_id INTEGER,
                    title TEXT,
                    source TEXT,
                    content TEXT,
                    embedding vector(384)
                );
            """)

    def count(self) -> int:
        """Return the number of documents/chunks in the store."""
        with self.conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM story_memory;")
            row = cur.fetchone()
            return int(row[0]) if row else 0

    def add_documents(
        self,
        chunks: list[dict[str, Any]],
        embeddings: list[list[float]],
    ) -> None:
        """Insert or upsert multiple chunk documents into PostgreSQL.

        Args:
            chunks: List of chunk dictionaries containing story_id, chapter, etc.
            embeddings: List of matching vector float lists.
        """
        if not chunks and not embeddings:
            return

        if len(chunks) != len(embeddings):
            raise ValueError("chunks and embeddings must have the same length.")

        with self.conn.cursor() as cur:
            for chunk, emb in zip(chunks, embeddings):
                story_id = chunk.get("story_id", "Story_001")
                chapter = chunk.get("chapter", 0)
                chunk_id = chunk.get("chunk_id", 0)
                title = chunk.get("title", "")
                source = chunk.get("source", "")
                content = chunk.get("content", "")

                doc_id = f"{story_id}_{chapter}_{chunk_id}"

                cur.execute("""
                    INSERT INTO story_memory (id, story_id, chapter, chunk_id, title, source, content, embedding)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s::vector)
                    ON CONFLICT (id) DO UPDATE SET
                        content = EXCLUDED.content,
                        embedding = EXCLUDED.embedding;
                """, (doc_id, story_id, chapter, chunk_id, title, source, content, emb))

    def upsert_embeddings(
        self,
        documents: list[dict[str, Any]],
        embeddings: list[list[float]],
    ) -> None:
        """Upsert a list of document metadata and matching vector embeddings.

        Fulfills the MemoryManager's required vector store contract.
        """
        if not documents and not embeddings:
            return

        if len(documents) != len(embeddings):
            raise ValueError("documents and embeddings must have the same length.")

        with self.conn.cursor() as cur:
            for doc, emb in zip(documents, embeddings):
                doc_id = doc["id"]
                doc_type = doc.get("type", "state")

                cur.execute("""
                    INSERT INTO story_memory (id, story_id, chapter, chunk_id, title, source, content, embedding)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s::vector)
                    ON CONFLICT (id) DO UPDATE SET
                        title = EXCLUDED.title,
                        embedding = EXCLUDED.embedding;
                """, (doc_id, "state", 0, 0, doc_type, "state", "", emb))

    def search(
        self,
        query_embedding: list[float],
        top_k: int = 5,
    ) -> list[dict[str, Any]]:
        """Perform cosine distance similarity search using pgvector (<=> operator).

        Args:
            query_embedding: The vector float list of the query.
            top_k: The number of closest matches to retrieve.

        Returns:
            List of matching records mapping to the Retriever result contract.
        """
        if not query_embedding:
            raise ValueError("query_embedding cannot be empty.")
        if top_k <= 0:
            raise ValueError("top_k must be greater than 0.")

        with self.conn.cursor() as cur:
            cur.execute("""
                SELECT id, story_id, chapter, chunk_id, title, source, content, (embedding <=> %s::vector) as distance
                FROM story_memory
                ORDER BY distance ASC
                LIMIT %s;
            """, (query_embedding, top_k))
            
            rows = cur.fetchall()
            results = []
            for row in rows:
                results.append({
                    "id": row[0],
                    "content": row[6],
                    "metadata": {
                        "story_id": row[1],
                        "chapter": row[2],
                        "chunk_id": row[3],
                        "title": row[4],
                        "source": row[5],
                    },
                    "distance": float(row[7]) if row[7] is not None else 0.0,
                })
            return results

    def delete_story(self, story_id: str) -> None:
        """Delete all chunks belonging to the given story_id."""
        if not story_id:
            raise ValueError("story_id cannot be empty.")
        with self.conn.cursor() as cur:
            cur.execute("DELETE FROM story_memory WHERE story_id = %s;", (story_id,))

    def reset(self) -> None:
        """Truncate the table to clear all entries."""
        with self.conn.cursor() as cur:
            cur.execute("TRUNCATE TABLE story_memory;")

    def close(self) -> None:
        """Safely close the connection."""
        if hasattr(self, "conn") and self.conn:
            self.conn.close()
