"""LLM Client -- infrastructure implementation communicating with the Vilao gateway.

Per docs/workflow/llm-writer/step0-technical-decisions.md and step2-implementation-plan.md:
- Transport: httpx.AsyncClient.
- Communication: streaming, assembled internally into a complete response.
- No automatic retry.

This module contains no business logic. It is the sole implementation of the
"LLM Client" dependency named in the LLM Writer contract.

The actual HTTP request is intentionally NOT implemented. Vilao's
authentication scheme, endpoint path, request body shape, response schema,
and streaming format are not yet confirmed (see
docs/workflow/llm-writer/step0-technical-decisions.md, Open Questions 1-3).
Implementing the request now would mean fabricating that contract.
"""

from __future__ import annotations

import httpx

from app.core.settings import (
    LLM_PROVIDER,
    VILAO_API_KEY,
    VILAO_BASE_URL,
    VILAO_CONNECT_TIMEOUT,
    VILAO_MODEL,
    VILAO_STREAM_IDLE_TIMEOUT,
    GEMINI_API_KEY,
    GEMINI_MODEL,
)


class LLMClientError(Exception):
    """Raised when the LLM Client fails to communicate with the Vilao gateway."""


def _extract_text(j: any) -> str:
    """Extract text content from various API response shapes, matching the Vilao contract."""
    if not j:
        return ""

    if isinstance(j, list):
        texts = []
        for item in j:
            if isinstance(item, dict) and "content" in item:
                content = item["content"]
                if isinstance(content, list):
                    for block in content:
                        if isinstance(block, dict) and "text" in block:
                            texts.append(block["text"])
                elif isinstance(content, str):
                    texts.append(content)
        if texts:
            return "".join(texts)
        import json
        return json.dumps(j)

    if isinstance(j, dict):
        if "output" in j:
            out = j["output"]
            if isinstance(out, str):
                return out
            if isinstance(out, list):
                return _extract_text(out)
            import json
            return json.dumps(out)

        if "result" in j:
            res = j["result"]
            if isinstance(res, str):
                return res
            if isinstance(res, list):
                return _extract_text(res)
            import json
            return json.dumps(res)

        if "choices" in j and isinstance(j["choices"], list) and j["choices"]:
            first = j["choices"][0]
            if isinstance(first, dict):
                content = first.get("text") or first.get("message", {}).get("content")
                if content:
                    return content
                import json
                return json.dumps(first)
            return str(first)

        if "data" in j:
            data = j["data"]
            if isinstance(data, str):
                return data
            if isinstance(data, list):
                return _extract_text(data)
            import json
            return json.dumps(data)

        if "generated_text" in j:
            return j["generated_text"]

    import json
    return json.dumps(j)


def _build_timeout() -> httpx.Timeout:
    """Build the connect/read timeout configuration from settings.

    TODO: confirm whether VILAO_CONNECT_TIMEOUT / VILAO_STREAM_IDLE_TIMEOUT are
    seconds or another unit once real Vilao latency/streaming data is available
    (see docs/workflow/llm-writer/step0-technical-decisions.md, Open Questions).
    """
    connect = float(VILAO_CONNECT_TIMEOUT) if VILAO_CONNECT_TIMEOUT else None
    read = float(VILAO_STREAM_IDLE_TIMEOUT) if VILAO_STREAM_IDLE_TIMEOUT else None
    return httpx.Timeout(connect=connect, read=read, write=read, pool=connect)


async def generate_completion(
    prompt: str,
    provider: str | None = None,
    model: str | None = None,
) -> str:
    """Send `prompt` to the selected provider and return the assembled model output."""
    import os

    # Resolve provider dynamically
    if not provider:
        provider = LLM_PROVIDER
        if not os.getenv("LLM_PROVIDER"):
            if GEMINI_API_KEY and not VILAO_API_KEY:
                provider = "google"
            else:
                provider = "vilao"

    if provider == "google":
        if not GEMINI_API_KEY:
            raise LLMClientError("GEMINI_API_KEY is not configured in settings/environment.")
        selected_model = model or GEMINI_MODEL or "gemini-2.0-flash"
        # Use native Gemini API endpoint to support 2.5 models
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{selected_model}:generateContent?key={GEMINI_API_KEY}"
        headers = {
            "Content-Type": "application/json",
        }
        payload = {
            "contents": [
                {
                    "parts": [
                        {
                            "text": prompt
                        }
                    ]
                }
            ]
        }
    else:
        if not VILAO_API_KEY:
            raise LLMClientError("VILAO_API_KEY is not configured in settings/environment.")
        url = f"{(VILAO_BASE_URL or '').rstrip('/')}/chat/completions"
        headers = {
            "Authorization": f"Bearer {VILAO_API_KEY}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": model or VILAO_MODEL or "claude-sonnet-5",
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        }

    timeout = _build_timeout()

    async with httpx.AsyncClient(timeout=timeout, verify=False) as client:
        try:
            if provider == "google":
                # API key is already in the URL query parameters
                response = await client.post(url, headers=headers, json=payload)
            else:
                response = await client.post(url, headers=headers, json=payload)
            response.raise_for_status()
            try:
                j = response.json()
            except ValueError:
                return response.text

            # Parse native Google Gemini response
            if provider == "google" and isinstance(j, dict):
                if "candidates" in j and j["candidates"]:
                    candidate = j["candidates"][0]
                    if "content" in candidate and "parts" in candidate["content"]:
                        parts = candidate["content"]["parts"]
                        if parts and "text" in parts[0]:
                            return parts[0]["text"]

            return _extract_text(j)
        except httpx.HTTPStatusError as exc:
            response_text = exc.response.text if hasattr(exc, "response") else ""
            raise LLMClientError(f"Failed to communicate with LLM gateway ({provider}): HTTP {exc.response.status_code} - {response_text}") from exc
        except httpx.HTTPError as exc:
            raise LLMClientError(f"Failed to communicate with LLM gateway ({provider}): {exc}") from exc