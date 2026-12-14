import pytest

from src.models import ProcessLibrary
from src.transformer import transform


class TestTransformHappyPath:
    def test_returns_process_library(self, sample_raw_dict):
        result = transform(sample_raw_dict)
        assert isinstance(result, ProcessLibrary)

    def test_name_and_description_preserved(self, sample_raw_dict):
        result = transform(sample_raw_dict)
        assert result.name == "Test Library"
        assert result.description == "Library description"

    def test_process_count(self, sample_raw_dict):
        result = transform(sample_raw_dict)
        assert len(result.processes) == 1

    def test_missing_optional_fields_coerced_to_none(self, sample_raw_dict):
        raw = {**sample_raw_dict}
        act = raw["processes"][0]["steps"][0]["activities"][0]
        # Remove optional keys entirely
        for field in ("stakeholders", "systems", "decisions", "inputs_outputs", "key_controls"):
            act.pop(field, None)

        result = transform(raw)
        activity = result.processes[0].steps[0].activities[0]
        for field in ("stakeholders", "systems", "decisions", "inputs_outputs", "key_controls"):
            assert getattr(activity, field) is None, f"{field} should be None"


class TestTransformValidation:
    def test_missing_ai_fit_raises_value_error(self, sample_raw_dict):
        raw = {**sample_raw_dict}
        raw["processes"][0]["steps"][0]["activities"][0]["ai_fit"] = None

        with pytest.raises(ValueError, match="ai_fit"):
            transform(raw)

    def test_missing_ai_fit_error_contains_field_path(self, sample_raw_dict):
        raw = {**sample_raw_dict}
        raw["processes"][0]["steps"][0]["activities"][0]["ai_fit"] = None

        with pytest.raises(ValueError) as exc_info:
            transform(raw)
        assert "processes[0]" in str(exc_info.value)

    def test_invalid_ai_fit_raises_value_error(self, sample_raw_dict):
        raw = {**sample_raw_dict}
        raw["processes"][0]["steps"][0]["activities"][0]["ai_fit"] = "not_valid"

        with pytest.raises(ValueError, match="ai_fit"):
            transform(raw)

    def test_invalid_ai_fit_error_contains_invalid_value(self, sample_raw_dict):
        raw = {**sample_raw_dict}
        raw["processes"][0]["steps"][0]["activities"][0]["ai_fit"] = "not_valid"

        with pytest.raises(ValueError) as exc_info:
            transform(raw)
        assert "not_valid" in str(exc_info.value)
