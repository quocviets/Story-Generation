# Contracts

Version: MVP

This document defines the public contracts of modules that currently exist.

Only modules that have been implemented, or are actively being implemented,
should have a contract in this document.

Contracts are added incrementally as development progresses.

Do not define contracts for future modules.

Implementation details belong in source code.

Architectural rationale belongs in `architecture.md`.

---

# Cross-Module Rules

The following rules apply to every module.

## Single Responsibility

Each module owns exactly one business responsibility.

---

## Communication

Modules communicate through public interfaces.

A module should never access another module's internal implementation.

---

## Dependency Direction

Business dependencies must follow the dependency direction defined in
`architecture.md`.

Reverse business dependencies are not allowed.

Infrastructure dependencies are exempt from this rule.

---

## State Ownership

A module may read shared state.

A module may only modify the state that it owns.

---

## Error Handling

Errors should be reported explicitly.

Modules should never silently ignore failures.

---

## Future Evolution

Contracts should evolve incrementally.

Do not introduce new responsibilities into existing modules without updating both this document and `architecture.md`.

---

## Contract Changes

A contract should be updated before or together with the implementation.

Do not change a module's public contract without updating this document.

---

# LLM Writer

## Responsibility

LLM Writer is responsible for generating a **Draft Chapter** from a Final Prompt, using an LLM Client to communicate with the underlying language model.

LLM Writer owns exactly one responsibility: turning a Final Prompt into generated chapter text. It does not decide what the chapter should contain beyond what the Final Prompt specifies, and it does not evaluate, persist, or act on the content it produces beyond returning it.

## Inputs

- **Final Prompt** -- the complete, ready-to-send prompt produced by Prompt Builder. LLM Writer accepts this as an opaque input; it does not inspect, assemble, or modify its internal structure.

No other input is accepted. LLM Writer does not accept Story State, Planning Result, Retrieved Context, or User Instruction directly -- those are Prompt Builder's responsibility to have already combined into the Final Prompt.

## Outputs

- **Draft Chapter** -- the complete, assembled chapter text produced from the Final Prompt.

Per the Story Lifecycle, this output is explicitly **not canonical content**. It may be held in memory, a session, or a temporary cache. LLM Writer's output boundary ends at producing this Draft Chapter as a complete unit; it does not determine or influence what happens to it afterward (Accept/Regenerate is an application-layer decision, not something LLM Writer participates in).

## Depends On

- **LLM Client** -- an infrastructure abstraction responsible for communicating with the underlying language model. LLM Writer depends only on this abstraction's public interface, not on any specific provider, gateway, or transport mechanism.

LLM Writer does not depend on any other business module (Planner, Retriever, Prompt Builder, Story Analyzer, Memory Manager). It receives the Final Prompt as a data artifact, not by calling the Prompt Builder module directly.

## Must NOT

- Must NOT plan (select events, milestones, or chapter goals).
- Must NOT retrieve context from any knowledge source.
- Must NOT build, assemble, or modify the prompt it receives.
- Must NOT analyze its own output.
- Must NOT update Story State, Memory, or any persistence layer.
- Must NOT persist the Draft Chapter or any other data.
- Must NOT decide whether a Draft Chapter is Accepted or Regenerated -- that decision belongs to the application-layer User Review step, not to LLM Writer.
- Must NOT decide whether a failure should be retried, or perform a retry itself -- retry decisions belong to the application layer.
- Must NOT depend on downstream business modules (Story Analyzer, Memory Manager, Persistence Layer).

## Errors

LLM Writer must report failures explicitly rather than silently swallowing them, consistent with the approved Retry Policy.

- Any failure from the LLM Client must be surfaced explicitly rather than returning a partial or fabricated Draft Chapter.
- If the LLM Client's output cannot be treated as valid chapter content (e.g., empty or malformed output), this must also be surfaced as an explicit error rather than passed through as a Draft Chapter.
- LLM Writer must not retry automatically under any circumstance; a single call attempt either produces a Draft Chapter or produces a reported failure.
- Retry decisions belong to the application layer, not to LLM Writer.

---

# Prompt Builder

## Responsibility

Prompt Builder is responsible for assembling the **Final Prompt** string by combining the User Request, Story State, Planning Result, and Retrieved Context with text templates loaded from the filesystem (`prompts/` directory).

## Inputs

- `user_request` (str): User instruction or prompt text.
- `story_state` (dict): Dictionary representing story metadata and details (such as title, theme, characters list).
- `planning_result` (str): The structured plan generated by the Planner.
- `retrieved_context` (list of dicts): Context chunks retrieved from pgvector by the Retriever.

## Outputs

- `final_prompt` (str): The fully formatted prompt ready for LLM Writer.

## Depends On

- **File System**: To read template files from the `prompts/` directory.

## Must NOT

- Must NOT perform vector database queries or any retrieval operations (Retriever's responsibility).
- Must NOT call the LLM Client or send prompts to LLM Writer (handled by outer driver/pipeline runner).
- Must NOT save, persist, or modify any database or story state.
- Must NOT hold internal state (it must be stateless).

## Errors

- Raise `FileNotFoundError` or custom template errors if required templates are missing or unreadable on disk.
- Raise `ValueError` if required parameters are missing or invalid.

---

# Retriever

## Responsibility

Retriever is responsible for performing semantic context search. It converts the text query into a vector representation using an embedding provider, and queries the vector database using a vector store client to retrieve the top K relevant text chunks.

## Inputs

- `query` (str): Search term or query phrase.
- `top_k` (int, default=5): Number of top results to retrieve.

## Outputs

- `results` (list of dicts): List of retrieved chunks. Each dictionary must contain:
  - `id` (str): Unique document identifier.
  - `content` (str): Text content of the chunk.
  - `metadata` (dict): Siêu dữ liệu đi kèm (`story_id`, `chapter`, `chunk_id`, `title`, `source`).
  - `distance` (float): Distance score showing similarity degree.

## Depends On

- **Embedding Provider**: Exposing `embed_query(text: str) -> list[float]`.
- **VectorStore**: Exposing `search(query_embedding: list[float], top_k: int) -> list[dict]`.

## Must NOT

- Must NOT generate prompts (Prompt Builder responsibility).
- Must NOT update memory or story state (Memory Manager responsibility).
- Must NOT write to or modify the database (Persistence Layer responsibility).
- Must NOT hold internal state (it must be stateless).

## Errors

- Raise `ValueError` if `query` is empty or only whitespace.
- Raise `ValueError` if `top_k` is less than or equal to 0.
- Propagate errors raised by downstream dependencies (Embedding Provider or VectorStore).