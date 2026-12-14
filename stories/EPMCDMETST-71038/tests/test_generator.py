import yaml
import pytest

from src.generator import generate, PROTECTED_FILES
from src.models import Activity, AIFit, Process, ProcessLibrary, Step


def _make_library_with_name(proc_name: str) -> ProcessLibrary:
    return ProcessLibrary(
        name="Test Library", description="desc",
        processes=[Process(
            id="P-01", name=proc_name, objective="obj",
            steps=[Step(
                id="S-01", name="Step", description="step desc",
                activities=[Activity(
                    id="A-01", name="Act", description="act desc",
                    ai_fit=AIFit.ai_agent,
                    ai_fit_rationale="Fully automatable",
                    ai_fit_boundary="Structured data only",
                )],
            )],
        )],
    )


class TestGenerateOutput:
    def test_writes_one_file_per_process(self, minimal_library, tmp_path):
        written = generate(minimal_library, tmp_path)
        assert len(written) == 1

    def test_output_yaml_parses_cleanly(self, minimal_library, tmp_path):
        written = generate(minimal_library, tmp_path)
        parsed = yaml.safe_load(written[0].read_text(encoding="utf-8"))
        assert isinstance(parsed, dict)

    def test_process_field_order(self, minimal_library, tmp_path):
        written = generate(minimal_library, tmp_path)
        parsed = yaml.safe_load(written[0].read_text(encoding="utf-8"))
        assert list(parsed.keys()) == ["id", "name", "objective", "steps"]

    def test_activity_field_order(self, minimal_library, tmp_path):
        written = generate(minimal_library, tmp_path)
        parsed = yaml.safe_load(written[0].read_text(encoding="utf-8"))
        act_keys = list(parsed["steps"][0]["activities"][0].keys())
        expected = [
            "id", "name", "description",
            "stakeholders", "systems", "decisions", "inputs_outputs", "key_controls",
            "ai_fit", "ai_fit_rationale", "ai_fit_boundary",
        ]
        assert act_keys == expected


class TestGenerateProtectedFiles:
    def test_protected_files_constant_contains_reference_yaml(self):
        assert "product-development-and-pricing.yaml" in PROTECTED_FILES

    def test_raises_value_error_for_protected_filename(self, tmp_path):
        lib = _make_library_with_name("Product Development And Pricing")
        with pytest.raises(ValueError, match="PROTECTED_FILES"):
            generate(lib, tmp_path)

    def test_no_files_written_when_guard_fires(self, tmp_path):
        lib = _make_library_with_name("Product Development And Pricing")
        before = set(tmp_path.glob("*.yaml"))
        with pytest.raises(ValueError):
            generate(lib, tmp_path)
        assert set(tmp_path.glob("*.yaml")) == before
