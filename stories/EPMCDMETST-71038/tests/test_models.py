import pytest
from pydantic import ValidationError

from src.models import Activity, AIFit, Process, ProcessLibrary, Step


class TestAIFit:
    def test_has_exactly_four_members(self):
        assert len(AIFit) == 4

    def test_expected_values(self):
        values = {e.value for e in AIFit}
        assert values == {"ai_agent", "agent_assisted", "human_led", "human_only"}


class TestActivity:
    def test_rejects_missing_ai_fit(self):
        with pytest.raises(ValidationError):
            Activity(
                id="A-01", name="Act", description="desc",
                ai_fit_rationale="r", ai_fit_boundary="b",
            )

    def test_rejects_invalid_ai_fit(self):
        with pytest.raises(ValidationError):
            Activity(
                id="A-01", name="Act", description="desc",
                ai_fit="robot_overlord",
                ai_fit_rationale="r", ai_fit_boundary="b",
            )

    def test_accepts_none_for_all_optional_content_fields(self, minimal_activity):
        for field in ("stakeholders", "systems", "decisions", "inputs_outputs", "key_controls"):
            assert getattr(minimal_activity, field) is None

    def test_valid_construction(self, minimal_activity):
        assert minimal_activity.ai_fit == AIFit.ai_agent.value


class TestProcessLibrary:
    def test_rejects_zero_processes(self):
        with pytest.raises(ValidationError):
            ProcessLibrary(name="Lib", description="d", processes=[])
