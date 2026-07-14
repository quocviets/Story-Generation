# LLM Writer — Step 1: Module Contract

Status: Approved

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
