from __future__ import annotations

import os

QUERY = "Ba người xuyên không"
TOP_K = 3

# --- LLM Writer configuration ---
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "google").lower()

VILAO_API_KEY = os.getenv("VILAO_API_KEY")
VILAO_BASE_URL = os.getenv("VILAO_BASE_URL")
VILAO_MODEL = os.getenv("VILAO_MODEL")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")

VILAO_CONNECT_TIMEOUT = os.getenv("VILAO_CONNECT_TIMEOUT") or os.getenv("LLM_CONNECT_TIMEOUT")
VILAO_STREAM_IDLE_TIMEOUT = os.getenv("VILAO_STREAM_IDLE_TIMEOUT") or os.getenv("LLM_STREAM_IDLE_TIMEOUT")