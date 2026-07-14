"""Memory Manager module -- applies Story Updates to canonical storage.

Per docs/workflow/memory-manager/step1-contract.md:
- Validates the story_update against the current_story_state.
- Applies changes to the in-memory state.
- Syncs to PostgreSQL (via persistence_gateway).
- Updates affected embeddings in the Vector Database (via vector_store).
- Refreshes the Redis Cache (via cache_client).
- Rolls back PostgreSQL if downstream writes fail.
"""

from __future__ import annotations

import copy
import logging
from typing import Any


logger = logging.getLogger(__name__)


class MemoryManager:
    """Orchestrates persisting Story Updates across all storage systems."""

    def __init__(
        self,
        persistence_gateway: Any,
        vector_store: Any,
        cache_client: Any,
        embedding_provider: Any,
    ) -> None:
        """Initialize MemoryManager with its injected dependencies.

        Args:
            persistence_gateway: Exposes `save(story_state: dict) -> None`
                                 and `rollback() -> None`.
            vector_store: Exposes `upsert_embeddings(documents: list[dict],
                          embeddings: list[list[float]]) -> None`.
            cache_client: Exposes `invalidate(keys: list[str]) -> None`.
            embedding_provider: Exposes `embed_texts(texts: list[str])
                                -> list[list[float]]`.
        """
        self.persistence_gateway = persistence_gateway
        self.vector_store = vector_store
        self.cache_client = cache_client
        self.embedding_provider = embedding_provider

    def apply_story_update(
        self,
        story_update: dict[str, Any],
        current_story_state: dict[str, Any],
    ) -> dict[str, Any]:
        """Validate, apply, and sync a Story Update.

        Args:
            story_update: Structured modification instructions from Story Analyzer.
            current_story_state: The current canonical story state.

        Returns:
            The new canonical story state after applying updates.

        Raises:
            ValueError: If story_update is empty/malformed or references
                        non-existent entities.
        """
        # --- 1. Validate ---
        self._validate_update(story_update, current_story_state)

        # --- 2. Apply changes to in-memory state ---
        updated_state = self._apply_changes(story_update, current_story_state)

        # --- 3. Sync storage (Postgres -> Vector DB -> Cache) ---
        self._sync_storage(story_update, updated_state)

        logger.info("Story update applied successfully.")
        return updated_state

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _validate_update(
        self,
        story_update: dict[str, Any],
        current_story_state: dict[str, Any],
    ) -> None:
        """Validate that the story_update is well-formed and references exist."""
        if not story_update:
            raise ValueError("story_update cannot be empty.")

        # Check that updated entities actually exist in the current state.
        updated_characters = story_update.get("characters", {})
        existing_characters = current_story_state.get("characters", {})

        for char_id in updated_characters:
            if char_id not in existing_characters:
                raise ValueError(
                    f"Character '{char_id}' does not exist in the current story state."
                )

        updated_events = story_update.get("events", {})
        existing_events = current_story_state.get("events", {})

        for event_id in updated_events:
            if event_id not in existing_events:
                raise ValueError(
                    f"Event '{event_id}' does not exist in the current story state."
                )

    def _apply_changes(
        self,
        story_update: dict[str, Any],
        current_story_state: dict[str, Any],
    ) -> dict[str, Any]:
        """Merge story_update into a deep copy of current_story_state."""
        updated_state = copy.deepcopy(current_story_state)

        # Merge character updates
        for char_id, char_changes in story_update.get("characters", {}).items():
            updated_state["characters"][char_id].update(char_changes)

        # Merge event updates
        for event_id, event_changes in story_update.get("events", {}).items():
            updated_state["events"][event_id].update(event_changes)

        # Merge any top-level metadata updates (e.g. title, chapter_count)
        for key, value in story_update.get("metadata", {}).items():
            updated_state[key] = value

        return updated_state

    def _sync_storage(
        self,
        story_update: dict[str, Any],
        updated_state: dict[str, Any],
    ) -> None:
        """Persist changes: PostgreSQL -> Vector DB -> Cache.

        If Vector DB or Cache writes fail, roll back the PostgreSQL
        transaction before re-raising.
        """
        # Step 1: Write to PostgreSQL
        self.persistence_gateway.save(updated_state)

        try:
            # Step 2: Update vector embeddings for changed text blocks
            self._update_embeddings(story_update)

            # Step 3: Invalidate relevant cache entries
            self._refresh_cache(story_update)

        except Exception:
            # Roll back PostgreSQL if downstream writes fail
            logger.error("Downstream write failed; rolling back PostgreSQL.")
            self.persistence_gateway.rollback()
            raise

    def _update_embeddings(self, story_update: dict[str, Any]) -> None:
        """Generate and upsert embeddings for updated text blocks."""
        documents: list[dict[str, Any]] = []
        texts: list[str] = []

        for char_id, char_changes in story_update.get("characters", {}).items():
            if "description" in char_changes:
                documents.append({"id": f"char_{char_id}", "type": "character"})
                texts.append(char_changes["description"])

        for event_id, event_changes in story_update.get("events", {}).items():
            if "description" in event_changes:
                documents.append({"id": f"event_{event_id}", "type": "event"})
                texts.append(event_changes["description"])

        if texts:
            embeddings = self.embedding_provider.embed_texts(texts)
            self.vector_store.upsert_embeddings(documents, embeddings)

    def _refresh_cache(self, story_update: dict[str, Any]) -> None:
        """Invalidate cache keys affected by the story update."""
        keys_to_invalidate: list[str] = []

        if story_update.get("characters"):
            keys_to_invalidate.append("characters")
        if story_update.get("events"):
            keys_to_invalidate.append("events")
        if story_update.get("metadata"):
            keys_to_invalidate.append("metadata")

        if keys_to_invalidate:
            self.cache_client.invalidate(keys_to_invalidate)
