AGENTS.md

Moon — AI Story Generation Engine

Project Overview

Moon is an AI Story Generation Engine for long-form story generation.
This is an application, not a reusable Python package.
Current priority is building a stable and maintainable MVP.


Source of Truth

The following documents are the project's source of truth:


docs/architecture.md
docs/contracts.md


If a referenced document does not yet exist, this AGENTS.md becomes the
temporary source of truth for that topic until the document is created.

If implementation conflicts with these documents:


Do not guess.
Explain the conflict.
Ask for clarification.


Never redesign the architecture unless explicitly requested.


Technology Stack

See: docs/architecture.md


High-Level Architecture

See: docs/architecture.md


Recommended Implementation Order

See: docs/architecture.md


Module Responsibilities

The following constraints define module boundaries.
They are intentionally brief.
Detailed contracts are defined in docs/contracts.md.

Planner

Must NOT


Generate chapters
Retrieve context
Update Story State


Retriever

Must NOT


Generate prompts
Update memory
Write to databases


Prompt Builder

Must NOT


Perform retrieval
Generate chapters


LLM Writer

Must NOT


Analyze output
Update memory


Story Analyzer

Must NOT


Generate chapters
Update databases


Memory Manager

Must NOT


Generate chapters


Persistence Layer

Must NOT


Contain business logic


Chunking

Must NOT


Generate embeddings
Store vectors
Perform retrieval


Embedding

Must NOT


Store vectors
Retrieve documents
Perform business logic



Module Boundaries

Each module owns its own responsibility.
Business logic should remain inside the owning module.
Avoid cross-module business logic.
A module may depend on another module's public interface, but it should not
implement another module's responsibility.

Infrastructure implementations may change without affecting business modules.
Infrastructure details must not leak into business modules.
Business modules should depend on the Persistence Layer rather than
database-specific implementations.

Business modules must operate only on canonical application state.
Application-level workflow decisions (such as user approval) are handled
outside business modules unless explicitly stated by the module's contract.

Dependencies must follow the direction defined in docs/architecture.md.
Reverse business dependencies are not allowed.


Project Structure


app/ — Application logic
configs/ — Runtime configuration
prompts/ — Prompt templates
data/ — Data files
docs/ — Documentation
scripts/ — Utility scripts
tests/ — Test suite


Subdirectories under app/ are created incrementally.
Only create a module directory when its implementation begins.
Do not scaffold the entire architecture in advance.

output/ and benchmark/ are not created yet — add them only when a concrete
feature needs to write output files or run benchmarks.


Design Principles


Keep the MVP simple.
Preserve existing behavior.
Prefer modifying existing code over rewriting it.
Reuse existing modules whenever possible.
One module should have one responsibility.
Avoid unnecessary abstractions.
Avoid premature optimization.
Prefer readability over cleverness.
Never guess project requirements.
Follow YAGNI (You Aren't Gonna Need It).


The repository should represent the CURRENT implementation, not future plans.
Do not create placeholder implementations. Do not implement speculative architecture.
This principle applies equally to source code and documentation.


Coding Standards


Write clean and readable code.
Keep functions cohesive.
Avoid duplicated logic.
Avoid hidden side effects.
Avoid global mutable state.
Preserve public APIs unless explicitly requested.
Update imports after moving files.
Do not introduce new dependencies without approval.
Keep public functions documented with concise docstrings when their behavior is not obvious.



File Changes


Prefer editing existing files.
Create new files only when they introduce a clear new responsibility.
Avoid unnecessary file fragmentation (e.g. utils.py, helpers.py, common.py, shared.py as dumping grounds).



Refactoring Rules

During refactoring:


Preserve behavior first.
Move files before rewriting code.
Refactor one module at a time.
Keep commits focused.
Avoid unnecessary file splitting.
Avoid architectural changes unless requested.



Decision Rules

When multiple solutions exist:


Choose the simplest solution.
Prefer extending existing modules.
Prefer configuration over hardcoded values.
Prefer maintainability over abstraction.
Prefer incremental improvements.
Ask before making architectural decisions.
Prefer explicit trade-offs over hidden assumptions.



Performance

Prefer simple and correct implementations.
Do not optimize for performance unless a measurable bottleneck has been identified.


Error Handling

Do not silently swallow exceptions.
Handle errors explicitly.
If recovery is impossible, fail clearly with a meaningful error message.


Testing

Before completing any task:


Run the smallest relevant test scope first.
Avoid running the full test suite unless necessary.
Verify imports.
Verify no circular dependencies.
Verify application startup if affected.
Never claim success without verification.


For new features:


Add or update tests when appropriate.



Security

Never:


Hardcode API keys
Hardcode passwords
Hardcode tokens
Commit secrets


Always use environment variables for sensitive configuration.


Logging


Do not remove existing logging.
Add logging only when it improves observability.
Avoid excessive logging.



Git


Do not create commits unless explicitly requested.
Do not rewrite Git history.
Do not push changes.
Do not create branches automatically.



Scope


Only modify files that are necessary for the requested task.
Avoid unrelated refactoring.
Avoid drive-by fixes.
If unrelated issues are discovered:

Report them.
Do not fix them unless explicitly requested.



Keep changes focused and minimal.



Out of Scope

Unless explicitly requested, do NOT:


Upgrade dependencies.
Reformat unrelated files.
Rename unrelated symbols.
Introduce new architecture.
Change project structure.
Fix unrelated warnings.
Remove deprecated code.
Perform drive-by refactoring.


If unrelated issues are discovered, report them instead of fixing them automatically.


Workflow

Before implementing:


Read the relevant modules.
Read the relevant documentation.
Explain your understanding.
Explain the implementation plan.
Explain potential risks.
Wait for approval.


If a task turns out to be larger than expected, stop and present a revised plan
instead of continuing silently.

During implementation:


Keep changes minimal.
Preserve existing behavior.
Explain important design decisions.


After implementation:


Summarize changes.
Report any limitations.
Report any remaining TODOs.



New Module Workflow

When implementing a module that does not yet exist, follow these steps in
order. Each numbered step must complete — and be approved, where noted —
before moving to the next. This workflow is the same for every module;
only the module name changes.

0. Technical Decision Review

Identify every technical decision required for this module (for example:
provider/client selection, sync vs async, configuration keys, timeout and
retry strategy, testing strategy). For each decision: explain why it
matters, list the available options, recommend one, and note trade-offs
and risks.

Do not guess. Wait for approval.

Once approved, these decisions become the current approved baseline for
this module. Any later change requires explicit approval, and the
relevant documentation must be updated.

1. Module Contract

Propose the contract, consistent with the approved technical decisions:


Responsibility
Inputs
Outputs
Depends On (reference the approved technical decision, e.g. "LLM
Client", not the underlying provider)
Must NOT
Errors


Do not write it into docs/contracts.md yet. Wait for approval.

Once approved, add the contract to docs/contracts.md. The contract
becomes the approved baseline for implementation. Any later change
requires explicit approval, and the contract must be updated before
implementation continues.

2. Implementation Planning

Propose which files will be created, which files will be modified, the
implementation order, the testing approach, and any risks. No code yet.

Wait for approval.

3. Bootstrap Module

Create only the directory and files required for this module (e.g.
app/writer/). Do not create directories for other modules.
Do not create placeholder files or future modules.

4. Implementation

Implement according to:


AGENTS.md
docs/architecture.md
the approved technical decisions
the approved contract
the approved implementation plan


5. Implementation Review

Check the implementation against the contract, the architecture, and
scope. Identify scope creep or over-engineering. Do not fix anything in
this step.

If the review identifies architectural or contract violations, return to
the appropriate earlier step (Technical Decision Review or Module
Contract) rather than patching around the issue during implementation.

Wait for approval before proceeding to Step 6.

6. Fix Review Issues

Fix only what Implementation Review identified. Do not refactor beyond
that.


Do not implement a new module before its contract has been approved
(Step 1). Do not create contracts for future modules.


Communication


Be concise.
Explain decisions when they are not obvious.
Do not explain common programming concepts unless asked.


When reporting completed work:


Summarize what changed.
Mention any assumptions.
Mention any remaining limitations.



Definition of Done

A task is considered complete only if:


The requested scope has been fully implemented.
Existing behavior is preserved unless intentionally changed.
Relevant tests pass.
Imports are valid.
No obvious dead code is introduced.
Documentation is updated if required.



When Unsure

Never guess.

Never silently choose between multiple valid implementations.

Instead:


Explain the uncertainty.
Present available options.
Recommend one option.
Wait for confirmation.


When in doubt, make the smallest correct change.

Consistency is more important than perfection.
# Workflow Artifacts

Each approved workflow step produces an artifact that must be persisted
before continuing to the next step.

Do not rely on conversation history as the source of truth.

For each module:

- Step 0 → `docs/workflow/<module>-step0.md`
- Step 1 → `docs/workflow/<module>-step1.md`
- Step 2 → `docs/workflow/<module>-step2.md`

These files contain the approved outputs of each workflow step.

Subsequent workflow steps must use the persisted workflow artifacts
instead of relying on chat history.

Workflow artifacts are implementation records, not architectural
documents.

The project's source-of-truth documents remain:

- AGENTS.md
- docs/architecture.md
- docs/contracts.md

Workflow artifacts exist only to preserve approved decisions between
sessions and make the workflow resumable.

## Workflow Artifact Persistence

After each workflow step is approved:

- Persist the approved artifact under `docs/workflow/<module>/`.
- Save only the final approved version.
- Do not include review comments, rejected alternatives, or conversation history.
- Subsequent workflow steps must use these persisted artifacts instead of relying on chat history.

These workflow artifacts are implementation records, not architectural documents.