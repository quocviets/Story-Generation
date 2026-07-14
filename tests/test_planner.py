"""Unit tests for the Planner module."""

from __future__ import annotations

import pytest

from app.planner.planner import Planner


# ---------------------------------------------------------------------------
# Fixtures / helpers
# ---------------------------------------------------------------------------

def _sample_story_state() -> dict:
    """Return a minimal story state with pending events and milestones."""
    return {
        "current_chapter": 14,
        "characters": {
            "char_001": {"name": "Arthur"},
            "char_002": {"name": "Elder Chen"},
        },
        "events": {
            "EVT_001": {
                "name": "Nhập môn Tông Phái",
                "status": "completed",
                "milestones": {},
            },
            "EVT_002": {
                "name": "Gặp Trưởng Lão",
                "status": "pending",
                "milestones": {
                    "MS_001": {
                        "goal": "Arthur gặp Elder Chen và nhận nhiệm vụ.",
                        "status": "pending",
                        "required_characters": ["Arthur", "Elder Chen"],
                        "required_locations": ["Outer Sect Hall"],
                        "tone": "calm",
                        "ending": "cliffhanger",
                    },
                    "MS_002": {
                        "goal": "Arthur hoàn thành nhiệm vụ đầu tiên.",
                        "status": "pending",
                        "required_characters": ["Arthur"],
                        "required_locations": ["Forest"],
                        "tone": "tense",
                        "ending": "resolution",
                    },
                },
            },
        },
    }


# ---------------------------------------------------------------------------
# Validation tests
# ---------------------------------------------------------------------------

def test_empty_story_state_raises_value_error() -> None:
    """Empty story_state must raise ValueError."""
    planner = Planner()

    with pytest.raises(ValueError, match="story_state cannot be empty"):
        planner.plan({})


def test_missing_events_key_raises_value_error() -> None:
    """story_state without 'events' must raise ValueError."""
    planner = Planner()

    with pytest.raises(ValueError, match="must contain an 'events' key"):
        planner.plan({"characters": {}})


def test_missing_characters_key_raises_value_error() -> None:
    """story_state without 'characters' must raise ValueError."""
    planner = Planner()

    with pytest.raises(ValueError, match="must contain a 'characters' key"):
        planner.plan({"events": {}})


def test_no_pending_event_raises_value_error() -> None:
    """When all events are completed, must raise ValueError."""
    planner = Planner()
    state = {
        "characters": {"c1": {"name": "A"}},
        "events": {
            "EVT_001": {"status": "completed", "milestones": {}},
        },
    }

    with pytest.raises(ValueError, match="No eligible event"):
        planner.plan(state)


def test_no_pending_milestone_raises_value_error() -> None:
    """When a pending event has no pending milestones, must raise ValueError."""
    planner = Planner()
    state = {
        "characters": {"c1": {"name": "A"}},
        "events": {
            "EVT_001": {
                "status": "pending",
                "milestones": {
                    "MS_001": {"status": "completed", "goal": "Done"},
                },
            },
        },
    }

    with pytest.raises(ValueError, match="No eligible milestone"):
        planner.plan(state)


# ---------------------------------------------------------------------------
# Successful planning tests
# ---------------------------------------------------------------------------

def test_successful_plan_returns_correct_structure() -> None:
    """A valid story state produces a planning result with all required keys."""
    planner = Planner()
    result = planner.plan(_sample_story_state())

    assert result["chapter"] == 15
    assert result["event_id"] == "EVT_002"
    assert result["milestone_id"] == "MS_001"
    assert result["goal"] == "Arthur gặp Elder Chen và nhận nhiệm vụ."
    assert result["required_characters"] == ["Arthur", "Elder Chen"]
    assert result["required_locations"] == ["Outer Sect Hall"]
    assert result["tone"] == "calm"
    assert result["ending"] == "cliffhanger"
    assert "user_instruction" not in result


def test_user_instruction_included_when_provided() -> None:
    """When user_instruction is given, it appears in the planning result."""
    planner = Planner()
    result = planner.plan(
        _sample_story_state(),
        user_instruction="Hãy thêm yếu tố hài hước.",
    )

    assert result["user_instruction"] == "Hãy thêm yếu tố hài hước."
    # Other keys still present
    assert result["chapter"] == 15
    assert result["event_id"] == "EVT_002"


def test_chapter_number_defaults_to_one_when_missing() -> None:
    """If current_chapter is not in story_state, chapter defaults to 1."""
    planner = Planner()
    state = _sample_story_state()
    del state["current_chapter"]

    result = planner.plan(state)

    assert result["chapter"] == 1


def test_plan_skips_completed_events() -> None:
    """Planner must skip completed events and select the first pending one."""
    planner = Planner()
    result = planner.plan(_sample_story_state())

    # EVT_001 is completed, so EVT_002 must be selected
    assert result["event_id"] == "EVT_002"
