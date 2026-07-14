"""FastAPI backend for the Chat UI.

Serves the static frontend and provides REST API endpoints
to interact with the existing AI story engine (app.writer.client).
"""

from __future__ import annotations

import json
import logging
import os
import re
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

# ---------------------------------------------------------------------------
# Bootstrap: ensure environment is loaded before importing settings
# ---------------------------------------------------------------------------
from app.core import bootstrap  # noqa: F401  — triggers .env loading
from app.database.vector_store import VectorStore
from app.embedding.embedding import SentenceTransformerEmbedding
from app.retriever.retriever import Retriever
from app.planner.planner import Planner
from app.prompt_builder.builder import build_prompt
from app.writer.writer import generate_draft_chapter
from app.story_analyzer.analyzer import StoryAnalyzer
from app.memory_manager.manager import MemoryManager
from app.chunking.story_chunking import split_text_recursive
from app.core.bootstrap import DATA_DIR
from app.core import bootstrap  # noqa: F401  — triggers .env loading

from app.core.settings import LLM_PROVIDER, VILAO_MODEL, GEMINI_MODEL
from app.writer.client import generate_completion, LLMClientError

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
ROOT_DIR = Path(__file__).resolve().parent.parent
CONVERSATIONS_DIR = ROOT_DIR / "data" / "conversations"
STORIES_DIR = DATA_DIR / "stories"
STATIC_DIR = Path(__file__).resolve().parent / "static"

CONVERSATIONS_DIR.mkdir(parents=True, exist_ok=True)
STORIES_DIR.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# FastAPI app
# ---------------------------------------------------------------------------
app = FastAPI(title="AI Story Chat", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Pydantic models
# ---------------------------------------------------------------------------

class ChatRequest(BaseModel):
    message: str
    conversation_id: str | None = None
    provider: str | None = None
    model: str | None = None
    story_id: str | None = None


class ChatResponse(BaseModel):
    reply: str
    conversation_id: str


class CreateStoryRequest(BaseModel):
    title: str
    description: str = ""
    genre: str = ""


class GenerateChapterRequest(BaseModel):
    user_instruction: str | None = None
    provider: str | None = None
    model: str | None = None
    story_id: str | None = None


# ---------------------------------------------------------------------------
# Conversation persistence helpers
# ---------------------------------------------------------------------------

def _conv_path(conv_id: str) -> Path:
    return CONVERSATIONS_DIR / f"{conv_id}.json"


def _load_conversation(conv_id: str) -> dict[str, Any]:
    p = _conv_path(conv_id)
    if not p.exists():
        raise HTTPException(status_code=404, detail="Conversation not found")
    return json.loads(p.read_text(encoding="utf-8"))


def _save_conversation(conv_id: str, data: dict[str, Any]) -> None:
    p = _conv_path(conv_id)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


# ---------------------------------------------------------------------------
# Story helpers
# ---------------------------------------------------------------------------

def _next_story_id() -> str:
    """Generate the next Story_XXX ID based on existing directories."""
    existing = []
    for d in STORIES_DIR.iterdir():
        if d.is_dir() and d.name.startswith("Story_"):
            try:
                num = int(d.name.split("_")[1])
                existing.append(num)
            except (ValueError, IndexError):
                pass
    next_num = max(existing, default=0) + 1
    return f"Story_{next_num:03d}"


def _story_dir(story_id: str) -> Path:
    return STORIES_DIR / story_id


def _story_state_path(story_id: str) -> Path:
    return _story_dir(story_id) / "story_state.json"


def _load_story_state(story_id: str) -> dict[str, Any]:
    p = _story_state_path(story_id)
    if not p.exists():
        raise HTTPException(status_code=404, detail=f"Story '{story_id}' not found")
    return json.loads(p.read_text(encoding="utf-8"))


def _save_story_state(story_id: str, state: dict[str, Any]) -> None:
    p = _story_state_path(story_id)
    p.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


def _get_story_conversations(story_id: str) -> list[dict[str, Any]]:
    """Get all conversations linked to a specific story."""
    results = []
    for f in CONVERSATIONS_DIR.glob("*.json"):
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
            if data.get("story_id") == story_id:
                results.append(data)
        except (json.JSONDecodeError, KeyError):
            continue
    return results


def _get_recent_discussion_messages(story_id: str, max_messages: int = 20) -> list[dict]:
    """Collect the most recent N messages from all conversations linked to a story."""
    convos = _get_story_conversations(story_id)
    all_messages = []
    for conv in convos:
        for msg in conv.get("messages", []):
            all_messages.append(msg)

    # Sort by timestamp descending and take the most recent N
    all_messages.sort(key=lambda m: m.get("timestamp", ""), reverse=True)
    return all_messages[:max_messages]


async def _summarize_discussion(messages: list[dict], provider: str | None, model: str | None) -> str:
    """Use the LLM to summarize discussion ideas from chat history."""
    if not messages:
        return ""

    chat_text = ""
    # Reverse to chronological order
    for msg in reversed(messages):
        role = "Tác giả" if msg["role"] == "user" else "AI"
        chat_text += f"{role}: {msg['content']}\n\n"

    summary_prompt = f"""Bạn là trợ lý biên tập truyện. Dưới đây là cuộc thảo luận giữa tác giả và AI về ý tưởng cốt truyện.
Hãy TÓM TẮT NGẮN GỌN các ý tưởng chính, quyết định đã thống nhất, và hướng đi sáng tạo mà tác giả mong muốn.
Chỉ liệt kê các điểm quan trọng, không viết dài. Nếu không có ý tưởng gì cụ thể, trả về chuỗi rỗng.

--- CUỘC THẢO LUẬN ---
{chat_text}
--- KẾT THÚC ---

TÓM TẮT Ý TƯỞNG:"""

    try:
        summary = await generate_completion(summary_prompt, provider, model)
        return summary.strip()
    except Exception as exc:
        logger.warning("Failed to summarize discussion: %s", exc)
        return ""


# ---------------------------------------------------------------------------
# API: Story CRUD
# ---------------------------------------------------------------------------

@app.post("/api/stories")
async def create_story(req: CreateStoryRequest):
    """Create a new story with its own directory and initial story_state.json."""
    story_id = _next_story_id()
    story_path = _story_dir(story_id)
    story_path.mkdir(parents=True, exist_ok=True)

    initial_state = {
        "title": req.title,
        "description": req.description,
        "genre": req.genre,
        "current_chapter": 0,
        "characters": {},
        "events": {},
        "created_at": datetime.now().isoformat(),
    }

    _save_story_state(story_id, initial_state)

    return {
        "story_id": story_id,
        "title": req.title,
        "description": req.description,
        "genre": req.genre,
        "created_at": initial_state["created_at"],
    }


@app.get("/api/stories")
async def list_stories():
    """Return all stories with metadata."""
    stories = []
    for d in sorted(STORIES_DIR.iterdir()):
        if not d.is_dir() or not d.name.startswith("Story_"):
            continue
        state_path = d / "story_state.json"
        if not state_path.exists():
            continue
        try:
            state = json.loads(state_path.read_text(encoding="utf-8"))
            # Count chapter files
            chapters = list(d.glob("chapter_*.md"))
            stories.append({
                "story_id": d.name,
                "title": state.get("title", "Untitled"),
                "description": state.get("description", ""),
                "genre": state.get("genre", ""),
                "current_chapter": state.get("current_chapter", 0),
                "chapter_count": len(chapters),
                "created_at": state.get("created_at", ""),
            })
        except (json.JSONDecodeError, KeyError):
            continue

    return stories


@app.get("/api/stories/{story_id}")
async def get_story(story_id: str):
    """Return full story state for a given story."""
    state = _load_story_state(story_id)
    story_path = _story_dir(story_id)
    chapters = sorted(story_path.glob("chapter_*.md"))
    chapter_list = []
    for ch in chapters:
        match = re.search(r"chapter_(\d+)\.md", ch.name)
        if match:
            chapter_list.append({
                "number": int(match.group(1)),
                "filename": ch.name,
                "size": ch.stat().st_size,
            })
    return {
        "story_id": story_id,
        "state": state,
        "chapters": chapter_list,
    }


@app.delete("/api/stories/{story_id}")
async def delete_story(story_id: str):
    """Delete a story and all its files."""
    story_path = _story_dir(story_id)
    if not story_path.exists():
        raise HTTPException(status_code=404, detail=f"Story '{story_id}' not found")

    import shutil
    shutil.rmtree(story_path)

    # Also clean up linked conversations
    for f in CONVERSATIONS_DIR.glob("*.json"):
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
            if data.get("story_id") == story_id:
                f.unlink()
        except Exception:
            pass

    return {"status": "deleted", "story_id": story_id}


# ---------------------------------------------------------------------------
# API: Chat
# ---------------------------------------------------------------------------

@app.post("/api/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    """Send a message to the AI and get a response."""
    conv_id = req.conversation_id or str(uuid.uuid4())
    conv_path = _conv_path(conv_id)

    # Load or create conversation
    if conv_path.exists():
        conv = json.loads(conv_path.read_text(encoding="utf-8"))
    else:
        conv = {
            "id": conv_id,
            "title": req.message[:60],
            "created_at": datetime.now().isoformat(),
            "story_id": req.story_id,
            "messages": [],
        }

    # Update story_id if provided and not yet set
    if req.story_id and not conv.get("story_id"):
        conv["story_id"] = req.story_id

    # Append user message
    conv["messages"].append({
        "role": "user",
        "content": req.message,
        "timestamp": datetime.now().isoformat(),
    })

    # Build context from conversation history (last 20 messages)
    history = conv["messages"][-20:]
    context_parts = []
    for msg in history:
        role_label = "User" if msg["role"] == "user" else "AI"
        context_parts.append(f"{role_label}: {msg['content']}")
    full_prompt = "\n".join(context_parts)

    # Call AI engine
    try:
        reply = await generate_completion(full_prompt, req.provider, req.model)
    except LLMClientError as exc:
        raise HTTPException(status_code=502, detail=str(exc))

    # Append AI response
    conv["messages"].append({
        "role": "assistant",
        "content": reply,
        "timestamp": datetime.now().isoformat(),
    })

    # Update title from first message if new
    if len(conv["messages"]) == 2:
        conv["title"] = req.message[:60]

    _save_conversation(conv_id, conv)

    return ChatResponse(reply=reply, conversation_id=conv_id)


# ---------------------------------------------------------------------------
# API: Conversations
# ---------------------------------------------------------------------------

@app.get("/api/conversations")
async def list_conversations(story_id: str | None = None):
    """Return all conversations sorted by most recent, optionally filtered by story_id."""
    conversations = []
    for f in CONVERSATIONS_DIR.glob("*.json"):
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
            # Filter by story_id if provided
            if story_id and data.get("story_id") != story_id:
                continue
            conversations.append({
                "id": data["id"],
                "title": data.get("title", "Untitled"),
                "created_at": data.get("created_at", ""),
                "message_count": len(data.get("messages", [])),
                "story_id": data.get("story_id"),
            })
        except (json.JSONDecodeError, KeyError):
            continue

    conversations.sort(key=lambda c: c["created_at"], reverse=True)
    return conversations


@app.get("/api/conversations/{conv_id}")
async def get_conversation(conv_id: str):
    """Return full conversation history."""
    return _load_conversation(conv_id)


@app.delete("/api/conversations/{conv_id}")
async def delete_conversation(conv_id: str):
    """Delete a conversation."""
    p = _conv_path(conv_id)
    if not p.exists():
        raise HTTPException(status_code=404, detail="Conversation not found")
    p.unlink()
    return {"status": "deleted"}


# ---------------------------------------------------------------------------
# API: Settings & Providers
# ---------------------------------------------------------------------------

@app.get("/api/settings")
async def get_settings():
    """Return current LLM provider and model info."""
    provider = LLM_PROVIDER
    model = GEMINI_MODEL if provider == "google" else (VILAO_MODEL or "unknown")
    return {
        "provider": provider,
        "model": model,
    }


@app.get("/api/providers")
async def get_providers():
    from app.core.settings import VILAO_API_KEY, GEMINI_API_KEY
    return {
        "google": {
            "configured": bool(GEMINI_API_KEY) and GEMINI_API_KEY != "YOUR_GOOGLE_GEMINI_API_KEY",
            "models": ["gemini-3.5-flash", "gemini-3.1-pro", "gemini-3.1-flash-lite", "gemini-2.0-flash", "gemini-1.5-pro", "gemini-1.5-flash"]
        },
        "vilao": {
            "configured": bool(VILAO_API_KEY),
            "models": ["occ/gemini-3.5-flash", "occ/gemini-3.0-pro", "occ/gemini-2.0-flash", "occ/claude-sonnet-5"]
        }
    }


# ---------------------------------------------------------------------------
# API: Generate Chapter (E2E Pipeline)
# ---------------------------------------------------------------------------

@app.post("/api/generate-chapter")
async def generate_chapter_endpoint(req: GenerateChapterRequest):
    # Resolve story_id — default to Story_001 for backward compatibility
    story_id = req.story_id or "Story_001"
    story_dir = STORIES_DIR / story_id
    state_path = story_dir / "story_state.json"

    if not state_path.exists():
        raise HTTPException(status_code=404, detail=f"Story state file not found for '{story_id}'")

    try:
        with open(state_path, "r", encoding="utf-8") as f:
            story_state = json.load(f)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to read story state: {exc}")

    # --- Chat-to-Plot Integration: Summarize discussion history ---
    discussion_summary = ""
    try:
        recent_messages = _get_recent_discussion_messages(story_id, max_messages=20)
        if recent_messages:
            discussion_summary = await _summarize_discussion(recent_messages, req.provider, req.model)
            logger.info("Discussion summary generated (%d chars)", len(discussion_summary))
    except Exception as exc:
        logger.warning("Discussion summarization skipped: %s", exc)

    from app.writer.client import generate_completion
    embedding_provider = SentenceTransformerEmbedding()
    db_store = VectorStore()
    retriever = Retriever(embedding_provider, db_store)
    planner = Planner()
    analyzer = StoryAnalyzer()

    class WebFileGateway:
        def __init__(self, path: Path):
            self.path = path
            self.backup = None
        def save(self, state: dict):
            if self.path.exists():
                self.backup = self.path.read_text(encoding="utf-8")
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump(state, f, ensure_ascii=False, indent=2)
        def rollback(self):
            if self.backup:
                self.path.write_text(self.backup, encoding="utf-8")

    class WebCache:
        def invalidate(self, keys: list[str]):
            logger.info("Cache keys invalidated: %s", keys)

    gateway = WebFileGateway(state_path)
    cache = WebCache()
    memory_manager = MemoryManager(
        persistence_gateway=gateway,
        vector_store=db_store,
        cache_client=cache,
        embedding_provider=embedding_provider,
    )

    has_pending = False
    for event in story_state.get("events", {}).values():
        if event.get("status") == "pending":
            has_pending = True
            break

    new_event_added = False
    new_event_name = ""
    if not has_pending:
        user_inst = req.user_instruction or "Tự do sáng tạo phù hợp diễn biến câu chuyện"

        # Enhance the event generation prompt with discussion context
        discussion_hint = ""
        if discussion_summary:
            discussion_hint = f"\n\nÝ TƯỞNG ĐÃ THẢO LUẬN VỚI TÁC GIẢ (rất quan trọng, cần tham khảo):\n{discussion_summary}\n"

        prompt = f"""Bạn là biên kịch chuyên nghiệp. Hãy đọc bối cảnh, nhân vật và các sự kiện đã có của truyện dưới đây:
Tên truyện: {story_state.get('title')}
Bối cảnh: {story_state.get('description')}
Nhân vật: {json.dumps(story_state.get('characters'), ensure_ascii=False, indent=2)}
Các sự kiện trước đó: {json.dumps(story_state.get('events'), ensure_ascii=False, indent=2)}
{discussion_hint}
Ý kiến/chỉ đạo của tác giả về hướng đi tiếp theo: "{user_inst}"

QUAN TRỌNG: Hãy tạo sự kiện TIẾN TRIỂN TỪ TỪ, từng bước nhỏ. KHÔNG nhảy cóc đến kết cục truyện.
Nếu tác giả đề cập mục tiêu dài hạn (ví dụ: trở thành Đại Đế), đó là đích đến cuối cùng, KHÔNG phải sự kiện tiếp theo.
Sự kiện tiếp theo phải là bước nhỏ tự nhiên tiếp nối diễn biến hiện tại.

Hãy sáng tạo ra Sự kiện tiếp theo (Event) của câu chuyện bao gồm 1 mốc sự kiện (Milestone) chi tiết. Xuất ra đúng cấu trúc JSON sau đây (không kèm văn bản nào khác ngoài JSON):
{{
    "name": "Tên ngắn gọn của sự kiện mới",
    "status": "pending",
    "milestones": {{
        "MS_001": {{
            "goal": "Mô tả mục tiêu/diễn biến cốt truyện cần xảy ra trong chương này",
            "status": "pending",
            "required_characters": ["Tên các nhân vật tham gia"],
            "required_locations": ["Địa điểm"],
            "tone": "giọng điệu chương (ví dụ: ấm áp, kịch tính, tò mò)",
            "ending": "cách kết thúc chương gợi mở"
        }}
    }}
}}
"""
        try:
            response_text = await generate_completion(prompt, req.provider, req.model)
            clean_text = response_text.strip()
            if clean_text.startswith("```"):
                lines = clean_text.splitlines()
                if lines[0].startswith("```json") or lines[0].startswith("```"):
                    clean_text = "\n".join(lines[1:-1]).strip()
            new_event = json.loads(clean_text)
            evt_id = f"EVT_{len(story_state.get('events', {})) + 1:03d}"
            story_state.setdefault("events", {})[evt_id] = new_event
            new_event_added = True
            new_event_name = new_event.get("name", "Sự kiện mới")
            gateway.save(story_state)
        except Exception as exc:
            logger.error("Failed to generate next event: %s", exc)
            evt_id = f"EVT_{len(story_state.get('events', {})) + 1:03d}"
            new_event = {
                "name": "Hành trình tiếp diễn",
                "status": "pending",
                "milestones": {
                    "MS_001": {
                        "goal": f"Các nhân vật tiếp tục phiêu lưu và thích nghi tại thế giới tu chân. {req.user_instruction or ''}",
                        "status": "pending",
                        "required_characters": ["Nam chính"],
                        "required_locations": ["Bên ngoài căn nhà gỗ"],
                        "tone": "nhẹ nhàng",
                        "ending": "tiếp tục hành trình"
                    }
                }
            }
            story_state.setdefault("events", {})[evt_id] = new_event
            new_event_added = True
            new_event_name = "Hành trình tiếp diễn"
            gateway.save(story_state)

    current_chapter = story_state.get("current_chapter", 0)
    next_chapter = current_chapter + 1

    try:
        planning_result = planner.plan(story_state, user_instruction=req.user_instruction or "")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"Planning failed: {exc}")

    retrieved_context = retriever.retrieve(query=planning_result["goal"], top_k=3)

    planning_str = (
        f"Mục tiêu chương: {planning_result['goal']}\n"
        f"Nhân vật yêu cầu: {', '.join(planning_result['required_characters'])}\n"
        f"Địa điểm yêu cầu: {', '.join(planning_result['required_locations'])}\n"
        f"Giọng điệu: {planning_result['tone']}\n"
        f"Kết thúc: {planning_result['ending']}"
    )

    # Inject discussion summary into planning string
    if discussion_summary:
        planning_str += f"\n\n--- Ý TƯỞNG ĐÃ THẢO LUẬN VỚI TÁC GIẢ ---\n{discussion_summary}\n--- KẾT THÚC Ý TƯỞNG ---"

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

    try:
        draft_chapter = await generate_draft_chapter(final_prompt, req.provider, req.model)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"LLM Writer generation failed: {exc}")

    try:
        story_update = await analyzer.analyze_chapter(draft_chapter, story_state, req.provider, req.model)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Story Analyzer parsing failed: {exc}")

    story_update.setdefault("metadata", {})["current_chapter"] = next_chapter
    target_event = planning_result["event_id"]
    story_update.setdefault("events", {})[target_event] = {"status": "completed"}

    try:
        updated_state = memory_manager.apply_story_update(story_update, story_state)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Memory Manager apply updates failed: {exc}")

    output_chapter_path = story_dir / f"chapter_{next_chapter:03d}.md"
    try:
        output_chapter_path.write_text(draft_chapter, encoding="utf-8")
    except Exception as exc:
        logger.error("Failed to save chapter file: %s", exc)

    try:
        text_chunks = split_text_recursive(draft_chapter, chunk_size=1000, overlap=100)
        new_chunks = []
        for idx, content in enumerate(text_chunks, 1):
            new_chunks.append({
                "story_id": story_state.get("title", story_id),
                "chapter": next_chapter,
                "chunk_id": idx,
                "title": f"Chương {next_chapter}",
                "source": output_chapter_path.name,
                "content": content
            })
        new_embeddings = embedding_provider.embed_chunks(new_chunks)
        db_store.add_documents(new_chunks, new_embeddings)
    except Exception as exc:
        logger.error("Vector DB synchronization failed: %s", exc)

    return {
        "story_id": story_id,
        "chapter_number": next_chapter,
        "chapter_title": f"Chương {next_chapter}: {planning_result.get('goal', 'Hành trình mới')}",
        "chapter_text": draft_chapter,
        "new_event_added": new_event_added,
        "new_event_name": new_event_name,
        "goal": planning_result["goal"],
        "tone": planning_result["tone"],
        "ending": planning_result["ending"],
        "discussion_used": bool(discussion_summary),
    }


# ---------------------------------------------------------------------------
# Serve frontend
# ---------------------------------------------------------------------------
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/")
async def serve_index():
    return FileResponse(str(STATIC_DIR / "index.html"))
