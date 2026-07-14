# Planner — Step 1: Module Contract

Status: Approved

## Responsibility

Planner reads the current Story State and user instruction, then produces a Planning Result dict that describes what the next chapter should accomplish (goal, characters, locations, tone, ending). Internally it runs Story Planner → Event Planner → Chapter Planner as sequential steps.

## Inputs

- `story_state` (dict): Current canonical story state (characters, events, milestones, progress).
- `user_instruction` (str): Optional user guidance for the next chapter.

## Outputs

- `planning_result` (dict): Contains `chapter`, `event_id`, `milestone_id`, `goal`, `required_characters`, `required_locations`, `tone`, `ending`.

## Depends On

- None (read-only, stateless, no external services).

## Must NOT

- Must NOT generate chapter content (LLM Writer responsibility).
- Must NOT retrieve context from vector database (Retriever responsibility).
- Must NOT update Story State or any database (Memory Manager responsibility).
- Must NOT call any LLM.

## Errors

- Raise `ValueError` if `story_state` is empty or missing required keys.
- Raise `ValueError` if no eligible event or milestone can be selected.
