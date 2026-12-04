import pytest

from src.generator import generate
from src.models import Activity, AIFit, Process, ProcessLibrary, Step
from src.validator import check_terminology, validate_all


def _make_library(rationale: str = "Fully agentic approach") -> ProcessLibrary:
    return ProcessLibrary(
        name="Test Library", description="desc",
        processes=[Process(
            id="P-01", name="Claims Processing", objective="obj",
            steps=[Step(
                id="S-01", name="Triage", description="step desc",
                activities=[Activity(
                    id="A-01", name="Review Claim", description="act desc",
                    ai_fit=AIFit.ai_agent,
                    ai_fit_rationale=rationale,
                    ai_fit_boundary="Structured data only",
                )],
            )],
        )],
    )


class TestValidateAll:
    def test_returns_empty_for_valid_directory(self, tmp_path):
        generate(_make_library(), tmp_path)
        assert validate_all(tmp_path) == []

    def test_returns_errors_for_missing_ai_fit(self, tmp_path):
        (tmp_path / "no-ai-fit.yaml").write_text(
            "name: X\nobjective: o\nsteps:\n  - name: S\n    activities:\n      - name: A\n",
            encoding="utf-8",
        )
        errors = validate_all(tmp_path)
        assert any("ai_fit" in e for e in errors)

    def test_returns_errors_for_unparseable_yaml(self, tmp_path):
        (tmp_path / "broken.yaml").write_text(": : : broken", encoding="utf-8")
        errors = validate_all(tmp_path)
        assert any("broken.yaml" in e and "unparseable" in e for e in errors)

    def test_error_includes_process_step_activity_path(self, tmp_path):
        (tmp_path / "path-test.yaml").write_text(
            "name: MyProc\nobjective: o\nsteps:\n"
            "  - name: MyStep\n    activities:\n      - name: MyAct\n",
            encoding="utf-8",
        )
        errors = validate_all(tmp_path)
        combined = " ".join(errors)
        assert "MyProc" in combined
        assert "MyStep" in combined
        assert "MyAct" in combined


class TestCheckTerminology:
    def test_returns_empty_for_clean_library(self):
        assert check_terminology(_make_library()) == []

    def test_flags_automation_lowercase(self):
        assert check_terminology(_make_library("Uses automation here")) != []

    def test_flags_automation_uppercase(self):
        assert check_terminology(_make_library("Uses AUTOMATION here")) != []

    def test_flags_already_automated(self):
        assert check_terminology(_make_library("This is already automated")) != []

    def test_does_not_flag_ai_agent(self):
        assert check_terminology(_make_library("Uses AI agent approach")) == []

    def test_violation_message_includes_field_name(self):
        violations = check_terminology(_make_library("Uses automation here"))
        assert any("ai_fit_rationale" in v for v in violations)

    def test_violation_message_includes_process_name(self):
        violations = check_terminology(_make_library("Uses automation here"))
        assert any("Claims Processing" in v for v in violations)
