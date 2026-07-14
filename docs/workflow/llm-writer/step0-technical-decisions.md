# LLM Writer — Step 0: Technical Decision Review

Status: Approved

## Already Approved Decisions

- Persistence: PostgreSQL + pgvector.
- User Review is an application-layer workflow, not a business module.
- LLM Writer produces a Draft Chapter (not canonical content).
- Only canonical content may be persisted.
- Claude Sonnet 5 is accessed through the Vilao gateway.
- LLM Client implementation: httpx.AsyncClient.
- Retry Policy: no automatic retry; LLM Writer reports failures explicitly; retry decisions belong to the application layer.

## Technical Decisions

### 1. LLM Client Implementation

**Decision:** httpx.AsyncClient, used to communicate with Claude Sonnet 5 via the Vilao gateway.

**Why it matters:** Determines the dependency footprint and how the request/response and streaming protocol are handled.

**Trade-offs:** Fully explicit, provider-agnostic HTTP calls, with no hidden SDK assumptions -- at the cost of building request/response handling directly against Vilao's API shape.

**Risk:** Exact Vilao request/response shape, authentication scheme, and streaming format are not yet confirmed.

### 2. Sync vs Async

**Decision:** Asynchronous.

**Why it matters:** The backend framework (FastAPI) is async-native, and chapter generation is a long-running external call; a synchronous call would block the event loop.

**Trade-offs:** Introduces the first async code path in app/, ahead of the FastAPI layer's own implementation -- a deliberate, justified exception rather than an established pattern.

### 3. Streaming vs Non-Streaming

**Decision:** Streaming communication with the provider. LLM Writer assembles the complete response internally and validates it once assembly is complete, consistent with architecture.md Section 6's Generate Flow (Receive Response -> Validate Response -> Generated Chapter).

**Why it matters:** Long-form generation benefits from early confirmation that the connection is alive rather than waiting on a single long-lived blocking call.

**Trade-offs:** Requires handling stream assembly and stream-specific failure modes (e.g., a stalled stream) that a non-streaming call would not have.

**Scope boundary:** Whether LLM Writer's own public interface exposes progressive output to its caller is not decided here -- its output is a complete Draft Chapter.

### 4. Timeout Strategy

**Decision:** Separate connect timeout and stream idle timeout, rather than a single fixed total-call timeout.

**Why it matters:** With streaming, a connection may legitimately stay open for a while as tokens arrive; a single fixed timeout is the wrong model for detecting a genuinely stalled stream versus a long-but-healthy generation.

**Risk:** Concrete timeout values are not yet known and require real observed Vilao latency/streaming behavior.

### 5. Retry Policy

**Decision:** No automatic retry. LLM Writer reports failures explicitly. Retry decisions belong to the application layer.

**Why it matters:** Keeps LLM Writer's failure behavior simple and predictable, with no hidden latency or hidden recovery logic, and avoids risk of amplifying load or triggering rate limits through internal retries.

**Trade-offs:** Transient/recoverable failures surface as errors on first occurrence; recovery is left entirely to the caller, consistent with the Story Lifecycle's user-driven Regenerate action.

### 6. Configuration Keys

**Decision:** Environment-based configuration, read via os.getenv(...), extending the existing app/core/settings.py pattern.

**Required keys:** Vilao API key, Vilao base URL, model identifier, connect timeout, stream idle timeout.

**Explicitly not needed:** Retry count/backoff keys (no automatic retry).

### 7. Testing Strategy

**Decision:** Mocked async unit tests as the primary strategy, covering successful generation, provider failure, invalid/empty output, and confirmation that no automatic retry occurs. An integration test against the real Vilao gateway is optional and must be explicitly opt-in (never run by default).

**Dependency:** Requires an async-capable test runner (e.g. pytest-asyncio), which is a new dependency pending approval.

### 8. Minimum Bootstrap Required

- Add httpx and the async test dependency to requirements.txt (pending approval).
- Add the required configuration keys to app/core/settings.py.
- Create app/writer/ module files only when implementation begins.

No dependency on any other unimplemented module exists -- LLM Writer can be implemented and unit-tested in isolation given only a Final Prompt as input.

## Open Questions

1. Vilao's authentication scheme (Authorization: Bearer, x-api-key, or other) -- affects configuration key naming.
2. Concrete connect-timeout and stream-idle-timeout values -- require real observed Vilao latency/streaming data.
3. Exact model identifier string Vilao expects for Claude Sonnet 5.
4. Approval of the new pytest-asyncio (or equivalent) test dependency.

## Recommendations Summary

| Decision | Recommendation |
|---|---|
| LLM client | httpx.AsyncClient |
| Sync vs Async | Asynchronous |
| Streaming vs Non-streaming | Streaming from the provider, assembled and validated before returning a Draft Chapter |
| Timeout strategy | Connect timeout + stream idle timeout; exact values open |
| Retry policy | No automatic retry; explicit failure reporting; application layer decides |
| Configuration keys | os.getenv-based, extending app/core/settings.py; no retry keys |
| Testing strategy | Mocked async unit tests primary; opt-in integration test optional; requires pytest-asyncio |
| Minimum bootstrap | Add dependencies + config keys; create app/writer/ files at implementation time |

## Risks

- Vilao API compatibility (request/response shape, auth scheme, streaming format) is not yet confirmed.
- Guessing timeout values without real Vilao latency/streaming data risks premature failures or undetected stalls.
- With no automatic retry, every transient failure is surfaced directly to the caller; recovery depends entirely on the application layer implementing retry-on-regenerate.
- pytest-asyncio (and httpx) are new dependencies requiring explicit approval before being added to requirements.txt.
- No .env/secret-loading convention currently exists in the repo and must be established before implementation.
