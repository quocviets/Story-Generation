# LLM Writer — Step 2: Implementation Plan

Status: Approved

## 1. Files to Create

| File | Purpose |
|---|---|
| app/writer/__init__.py | Package marker, exposes LLM Writer's public interface. |
| app/writer/writer.py | The business module: accepts a Final Prompt, calls the LLM Client, and returns a Draft Chapter or an explicit failure, per the approved contract. Contains no provider-specific HTTP logic. |
| app/writer/client.py | The concrete LLM Client -- the infrastructure implementation of the contract's "Depends On: LLM Client." Its only responsibility is communicating with the Vilao gateway using httpx.AsyncClient. |
| tests/test_writer.py | Unit tests verifying writer.py's contract behavior, with client.py mocked. |

No interfaces, protocols, factories, dependency injection, or multi-provider support are introduced. client.py is a concrete implementation, not an abstraction layer -- it exists because the approved contract names "LLM Client" as a dependency, and this file is that dependency's one and only implementation.

## 2. Files to Modify

| File | Change |
|---|---|
| app/core/settings.py | Add the required configuration keys: Vilao API key, base URL, model identifier, connect timeout, stream idle timeout. |
| app/core/__init__.py | Re-export the new settings constants, following the existing pattern. |
| requirements.txt | Add httpx and the async test dependency needed to run async tests. |

## 3. Responsibility of Each File

- **app/writer/writer.py** -- Owns the responsibility defined in the contract: accept a Final Prompt, call the LLM Client (client.py), and return a Draft Chapter or an explicit failure. Contains no HTTP-level logic, no prompt-building, no persistence, no analysis, no retry.
- **app/writer/client.py** -- Owns communication with the Vilao gateway via httpx.AsyncClient. This is where provider-specific request/response handling lives, kept out of writer.py.
- **app/writer/__init__.py** -- Exposes only the public entry point defined by the contract.
- **tests/test_writer.py** -- Verifies writer.py's contract behavior with client.py mocked; no real network calls.

## 4. Public Interface

A single async callable exposed from app/writer/, taking a **Final Prompt** and returning either a **Draft Chapter** or an explicit failure. This is the only public surface, matching the approved contract exactly.

## 5. Implementation Order

1. Add the required configuration keys to app/core/settings.py and re-export via app/core/__init__.py.
2. Implement client.py: communicate with the Vilao gateway via httpx.AsyncClient.
3. Implement writer.py: call client.py, validate the result, and return a Draft Chapter or an explicit failure.
4. Write tests/test_writer.py against a mocked client.py, covering the contract's success and failure behaviors.

## 6. Testing Plan

Tests verify contract behavior only:

- Successful generation returns a valid Draft Chapter.
- A provider failure is reported explicitly rather than a Draft Chapter.
- An invalid or unusable model output is reported explicitly rather than returned as a Draft Chapter.
- No automatic retry occurs: exactly one call attempt happens per invocation in every case, including failures.

All tests use a mocked client.py; no real network calls in the default test run.

## 7. Risks

- **Dependency approval:** httpx and the async test dependency are not currently in requirements.txt and require approval before being added.
- **Vilao API compatibility:** The exact request/response shape, authentication scheme, and streaming format Vilao expects are not yet confirmed, affecting client.py's implementation.
- **Timeout configuration:** Connect and stream idle timeout values are not yet known and must come from real observed Vilao behavior rather than assumed defaults.
