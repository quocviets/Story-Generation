"""Planner module -- deterministic chapter planning logic.

Per docs/workflow/planner/step1-contract.md:
- Reads story_state and optional user_instruction.
- Runs Story Planner -> Event Planner -> Chapter Planner internally.
- Returns a planning_result dict describing the next chapter.
- No LLM calls, no database writes, no context retrieval.
"""

from __future__ import annotations

import logging
from typing import Any


logger = logging.getLogger(__name__)


class Planner:
    """Stateless planner that produces a Planning Result for the next chapter."""

    def plan(
        self,
        story_state: dict[str, Any],
        user_instruction: str = "",
    ) -> dict[str, Any]:
        """Produce a Planning Result for the next chapter.

        Args:
            story_state: Current canonical story state containing at minimum
                         ``events`` and ``characters`` keys.
            user_instruction: Optional user guidance for the chapter.

        Returns:
            A planning result dict with keys: chapter, event_id,
            milestone_id, goal, required_characters, required_locations,
            tone, ending.

        Raises:
            ValueError: If story_state is empty, missing required keys,
                        or no eligible event/milestone can be selected.
        """
        self._validate_story_state(story_state)

        # Step 1: Story Planner — determine current story goal and select event
        selected_event = self._select_event(story_state)

        # Step 2: Event Planner — select milestone within the event
        selected_milestone = self._select_milestone(selected_event)

        # Step 3: Chapter Planner — build the chapter plan
        planning_result = self._build_chapter_plan(
            story_state,
            selected_event,
            selected_milestone,
            user_instruction,
        )

        logger.info(
            "Planning complete: chapter=%s, event=%s, milestone=%s",
            planning_result["chapter"],
            planning_result["event_id"],
            planning_result["milestone_id"],
        )
        return planning_result

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _validate_story_state(self, story_state: dict[str, Any]) -> None:
        """Validate that story_state has required structure."""
        if not story_state:
            raise ValueError("story_state cannot be empty.")

        if "events" not in story_state:
            raise ValueError("story_state must contain an 'events' key.")

        if "characters" not in story_state:
            raise ValueError("story_state must contain a 'characters' key.")

    def _select_event(self, story_state: dict[str, Any]) -> dict[str, Any]:
        """Select the first pending event from the story state."""
        events = story_state["events"]

        for event_id, event_data in events.items():
            if event_data.get("status") == "pending":
                return {"event_id": event_id, **event_data}

        raise ValueError("No eligible event with status 'pending' found.")

    def _select_milestone(self, selected_event: dict[str, Any]) -> dict[str, Any]:
        """Select the first pending milestone within the selected event."""
        milestones = selected_event.get("milestones", {})

        for ms_id, ms_data in milestones.items():
            if ms_data.get("status") == "pending":
                return {"milestone_id": ms_id, **ms_data}

        raise ValueError(
            f"No eligible milestone with status 'pending' found "
            f"in event '{selected_event['event_id']}'."
        )

    def _build_chapter_plan(
        self,
        story_state: dict[str, Any],
        selected_event: dict[str, Any],
        selected_milestone: dict[str, Any],
        user_instruction: str,
    ) -> dict[str, Any]:
        """Assemble the final Planning Result dict."""
        chapter_number = story_state.get("current_chapter", 0) + 1

        planning_result: dict[str, Any] = {
            "chapter": chapter_number,
            "event_id": selected_event["event_id"],
            "milestone_id": selected_milestone["milestone_id"],
            "goal": selected_milestone.get("goal", ""),
            "required_characters": selected_milestone.get("required_characters", []),
            "required_locations": selected_milestone.get("required_locations", []),
            "tone": selected_milestone.get("tone", "neutral"),
            "ending": selected_milestone.get("ending", "open"),
        }

        if user_instruction:
            planning_result["user_instruction"] = user_instruction

        return planning_result
