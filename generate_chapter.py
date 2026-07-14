"""End-to-end AI Story Generation Pipeline Orchestrator.

Orchestrates all implemented modules:
- Planner: Plans chapter goals.
- Retriever: Pulls semantic history from PostgreSQL pgvector.
- Prompt Builder: Formats input context into the LLM prompt.
- LLM Writer: Generates the new chapter text (using Vilao).
- Story Analyzer: Processes output text to extract character state changes.
- Memory Manager: Updates state files and syncs databases.
"""

from __future__ import annotations

import asyncio
import json
import logging
import sys
from pathlib import Path

# Core configurations
from app.core.bootstrap import configure_environment, DATA_DIR

# Business and Infrastructure Modules
from app.database.vector_store import VectorStore
from app.embedding.embedding import SentenceTransformerEmbedding
from app.retriever.retriever import Retriever
from app.planner.planner import Planner
from app.prompt_builder.builder import build_prompt
from app.writer.writer import generate_draft_chapter
from app.story_analyzer.analyzer import StoryAnalyzer
from app.memory_manager.manager import MemoryManager


# ---------------------------------------------------------------------------
# Infrastructure Wrappers for MVP
# ---------------------------------------------------------------------------

class FilePersistenceGateway:
    """Saves story state changes back to story_state.json with backup rollback."""

    def __init__(self, state_path: Path) -> None:
        self.state_path = state_path
        self.backup_data = None

    def save(self, story_state: dict) -> None:
        if self.state_path.exists():
            self.backup_data = self.state_path.read_text(encoding="utf-8")
        with open(self.state_path, "w", encoding="utf-8") as f:
            json.dump(story_state, f, ensure_ascii=False, indent=2)
        logging.info("Story state saved to: %s", self.state_path)

    def rollback(self) -> None:
        if self.backup_data:
            self.state_path.write_text(self.backup_data, encoding="utf-8")
            logging.info("Rolled back story state to previous backup.")


class MockCacheClient:
    """Mock Redis cache client logging cache invalidations."""

    def invalidate(self, keys: list[str]) -> None:
        logging.info("Cache keys invalidated: %s", keys)


# ---------------------------------------------------------------------------
# Async Orchestrator Pipeline
# ---------------------------------------------------------------------------

async def generate_next_chapter() -> None:
    # 1. Configure runtime environment
    configure_environment()
    
    story_dir = DATA_DIR / "stories" / "Story_001"
    state_path = story_dir / "story_state.json"
    
    if not state_path.exists():
        logging.error("Initial story state not found at: %s", state_path)
        sys.exit(1)

    logging.info("=" * 60)
    logging.info("STARTING STORIES GENERATION ENGINE")
    logging.info("=" * 60)

    # 2. Initialize Infrastructure & Services
    logging.info("Initializing embedding models...")
    embedding_provider = SentenceTransformerEmbedding()
    
    logging.info("Connecting database storage...")
    db_store = VectorStore()
    
    retriever = Retriever(embedding_provider, db_store)
    planner = Planner()
    analyzer = StoryAnalyzer()  # Uses Vilao default generate_completion
    
    gateway = FilePersistenceGateway(state_path)
    cache = MockCacheClient()
    memory_manager = MemoryManager(
        persistence_gateway=gateway,
        vector_store=db_store,
        cache_client=cache,
        embedding_provider=embedding_provider,
    )

    # 3. Load Current Story State
    logging.info("Loading current story state...")
    with open(state_path, "r", encoding="utf-8") as f:
        story_state = json.load(f)

    current_chapter = story_state.get("current_chapter", 1)
    next_chapter = current_chapter + 1
    logging.info("Current Chapter: %s -> Generating Chapter: %s", current_chapter, next_chapter)

    # 4. Step 1: Planner
    logging.info("Planner: Building next chapter milestones...")
    try:
        planning_result = planner.plan(story_state)
    except ValueError as exc:
        logging.error("Planning failed: %s", exc)
        sys.exit(1)

    logging.info("Selected Event ID: %s", planning_result["event_id"])
    logging.info("Chapter Goal: %s", planning_result["goal"])

    # 5. Step 2: Retriever (Querying relevant context)
    logging.info("Retriever: Querying historical context from database...")
    retrieved_context = retriever.retrieve(query=planning_result["goal"], top_k=3)
    logging.info("Retrieved %s relevant history chunks.", len(retrieved_context))

    # 6. Step 3: Prompt Builder
    logging.info("Prompt Builder: Formatting LLM prompt...")
    # Serialize planning results for builder format compatibility
    planning_str = (
        f"Mục tiêu chương: {planning_result['goal']}\n"
        f"Nhân vật yêu cầu: {', '.join(planning_result['required_characters'])}\n"
        f"Địa điểm yêu cầu: {', '.join(planning_result['required_locations'])}\n"
        f"Giọng điệu: {planning_result['tone']}\n"
        f"Kết thúc: {planning_result['ending']}"
    )

    # Convert characters dict to list for Prompt Builder compatibility
    builder_state = story_state.copy()
    if isinstance(story_state.get("characters"), dict):
        builder_state["characters"] = [
            {
                "name": info.get("name", "Vô danh"),
                "role": info.get("role", "Chưa rõ"),
                "description": info.get("description", ""),
            }
            for info in story_state["characters"].values()
        ]

    final_prompt = build_prompt(
        user_request="Viết chương truyện tiếp theo.",
        story_state=builder_state,
        planning_result=planning_str,
        retrieved_context=retrieved_context,
    )

    # 7. Step 4: LLM Writer
    logging.info("LLM Writer: Generating chapter draft text from LLM Client...")
    try:
        draft_chapter = await generate_draft_chapter(final_prompt)
    except Exception as exc:
        logging.error("LLM Generation failed", exc_info=True)
        sys.exit(1)

    logging.info("Successfully generated Chapter %s draft (Length: %s chars).", next_chapter, len(draft_chapter))

    # 8. Step 5: Story Analyzer
    logging.info("Story Analyzer: Processing generated text into structured state updates...")
    try:
        story_update = await analyzer.analyze_chapter(draft_chapter, story_state)
    except Exception as exc:
        logging.error("Output analysis failed: %s", exc)
        sys.exit(1)

    logging.info("Parsed updates: Characters=%s, Events=%s, Metadata=%s", 
                 list(story_update.get("characters", {}).keys()),
                 list(story_update.get("events", {}).keys()),
                 story_update.get("metadata", {}))

    # Force metadata update to correctly advance chapter progress
    story_update["metadata"]["current_chapter"] = next_chapter
    # Complete the milestone/event that was pending
    target_event = planning_result["event_id"]
    story_update["events"][target_event] = {"status": "completed"}

    # 9. Step 6: Memory Manager (Persist state updates and save files)
    logging.info("Memory Manager: Syncing changes to PostgreSQL, pgvector, and Disk...")
    try:
        updated_state = memory_manager.apply_story_update(story_update, story_state)
    except Exception as exc:
        logging.error("State synchronization failed: %s", exc)
        sys.exit(1)

    # Save the generated chapter file to disk
    output_chapter_path = story_dir / f"chapter_{next_chapter:03d}.md"
    output_chapter_path.write_text(draft_chapter, encoding="utf-8")
    logging.info("Chapter file saved successfully to: %s", output_chapter_path)

    # 10. Sync the newly generated Chapter back into Vector Database so it is retrievable next time!
    logging.info("Indexing Chapter %s into Vector Database for future RAG retrieval...", next_chapter)
    # Simple chunking for the new chapter
    from app.chunking.story_chunking import split_text_recursive
    text_chunks = split_text_recursive(draft_chapter, chunk_size=1000, overlap=100)
    
    new_chunks = []
    for idx, content in enumerate(text_chunks, 1):
        new_chunks.append({
            "story_id": story_state.get("title", "Story_001"),
            "chapter": next_chapter,
            "chunk_id": idx,
            "title": f"Chương {next_chapter}",
            "source": output_chapter_path.name,
            "content": content
        })
    
    new_embeddings = embedding_provider.embed_chunks(new_chunks)
    db_store.add_documents(new_chunks, new_embeddings)

    logging.info("=" * 60)
    logging.info("PIPELINE COMPLETED SUCCESSFULY!")
    logging.info("Generated Chapter %s text preview:", next_chapter)
    logging.info("-" * 40)
    logging.info(draft_chapter[:500] + "\n... [Văn bản bị cắt bớt] ...")
    logging.info("=" * 60)


if __name__ == "__main__":
    asyncio.run(generate_next_chapter())
