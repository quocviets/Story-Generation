# Planner — Step 0: Technical Decision Review

Status: Approved

## Technical Decisions

- **Sync vs Async**: Synchronous. Planning is a deterministic, CPU-bound process (no LLM calls, no I/O).
- **Sub-planners**: Per Pipeline.md, Planner has 3 layers: Story Planner → Event Planner → Chapter Planner. For MVP, these are internal methods of a single `Planner` class (not separate modules).
- **No LLM calls**: Planner selects events/milestones based on Story State rules. It does NOT call any LLM.
- **No database writes**: Planner is read-only. It reads Story State and produces a Planning Result dict.
- **Dependency Injection**: Inject `story_state` as a parameter to `plan()`. No external dependencies needed for MVP.
- **Testing**: Unit tests with hardcoded Story State fixtures.
