"""FastAPI backend for the Chat UI.

Serves the static frontend and provides REST API endpoints
to interact with the existing AI story engine (app.writer.client).
"""

from __future__ import annotations

import json
import logging
import os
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

from app.core.settings import LLM_PROVIDER, VILAO_MODEL, GEMINI_MODEL
from app.writer.client import generate_completion, LLMClientError

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
ROOT_DIR = Path(__file__).resolve().parent.parent
CONVERSATIONS_DIR = ROOT_DIR / "data" / "conversations"
STATIC_DIR = Path(__file__).resolve().parent / "static"

CONVERSATIONS_DIR.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# FastAPI app
# ---------------------------------------------------------------------------
app = FastAPI(title="AI Story Chat", version="1.0.0")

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


class ChatResponse(BaseModel):
    reply: str
    conversation_id: str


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
# API endpoints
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
            "messages": [],
        }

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
        reply = await generate_completion(full_prompt)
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


@app.get("/api/conversations")
async def list_conversations():
    """Return all conversations (id, title, created_at) sorted by most recent."""
    conversations = []
    for f in CONVERSATIONS_DIR.glob("*.json"):
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
            conversations.append({
                "id": data["id"],
                "title": data.get("title", "Untitled"),
                "created_at": data.get("created_at", ""),
                "message_count": len(data.get("messages", [])),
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


@app.get("/api/settings")
async def get_settings():
    """Return current LLM provider and model info."""
    provider = LLM_PROVIDER
    model = GEMINI_MODEL if provider == "google" else (VILAO_MODEL or "unknown")
    return {
        "provider": provider,
        "model": model,
    }


# ---------------------------------------------------------------------------
# Serve frontend
# ---------------------------------------------------------------------------
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/")
async def serve_index():
    return FileResponse(str(STATIC_DIR / "index.html"))
