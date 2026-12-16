import pytest

from src.generator import generate
from src.models import Activity, AIFit, Process, ProcessLibrary, Step
from src.validator import (
    check_terminology,
    check_terminology_dict,
    validate_all,
    _detect_schema,
)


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


class TestDetectSchema:
    def test_detects_pydantic_schema(self):
        assert _detect_schema({"steps": [], "name": "x"}) == "pydantic"

    def test_detects_reference_schema(self):
        assert _detect_schema({"stages": [], "title": "x"}) == "reference"

    def test_unknown_schema(self):
        assert _detect_schema({"slug": "x"}) == "unknown"


class TestValidateAllReferenceSchema:
    def _ref_yaml(self, support: str = "agent_assisted") -> str:
        return (
            f"slug: test\ntitle: Test Process\nsummary: A process.\n"
            f"stages:\n"
            f"  - id: s1\n    name: Stage One\n    does: desc\n"
            f"    agentic:\n      support: {support}\n      does: d\n      limit: l\n"
        )

    def test_valid_reference_yaml_passes(self, tmp_path):
        (tmp_path / "test.yaml").write_text(self._ref_yaml(), encoding="utf-8")
        assert validate_all(tmp_path) == []

    def test_missing_title_and_slug_flagged(self, tmp_path):
        (tmp_path / "test.yaml").write_text(
            "summary: s\nstages:\n  - id: s1\n    name: S\n    agentic:\n      support: agent\n",
            encoding="utf-8",
        )
        errors = validate_all(tmp_path)
        assert any("title" in e or "slug" in e for e in errors)

    def test_missing_stages_flagged(self, tmp_path):
        (tmp_path / "test.yaml").write_text(
            "title: T\nstages: []\n", encoding="utf-8"
        )
        errors = validate_all(tmp_path)
        assert any("no stages" in e for e in errors)

    def test_missing_agentic_block_flagged(self, tmp_path):
        (tmp_path / "test.yaml").write_text(
            "title: T\nstages:\n  - id: s1\n    name: S\n    does: d\n",
            encoding="utf-8",
        )
        errors = validate_all(tmp_path)
        assert any("agentic" in e for e in errors)

    def test_missing_agentic_support_flagged(self, tmp_path):
        (tmp_path / "test.yaml").write_text(
            "title: T\nstages:\n  - id: s1\n    name: S\n    agentic:\n      does: d\n",
            encoding="utf-8",
        )
        errors = validate_all(tmp_path)
        assert any("agentic.support" in e for e in errors)

    def test_invalid_support_value_flagged(self, tmp_path):
        (tmp_path / "test.yaml").write_text(
            self._ref_yaml(support="fully_automated"), encoding="utf-8"
        )
        errors = validate_all(tmp_path)
        assert any("not valid" in e for e in errors)

    def test_unknown_schema_flagged(self, tmp_path):
        (tmp_path / "test.yaml").write_text(
            "slug: x\nsummary: s\n", encoding="utf-8"
        )
        errors = validate_all(tmp_path)
        assert any("unrecognised schema" in e for e in errors)


class TestCheckTerminologyDict:
    def test_clean_dict_returns_empty(self):
        data = {"title": "Claims", "summary": "An AI agent driven process."}
        assert check_terminology_dict(data, "test.yaml") == []

    def test_flags_automation_in_nested_string(self):
        data = {"stages": [{"agentic": {"does": "Uses automation here"}}]}
        violations = check_terminology_dict(data, "test.yaml")
        assert len(violations) == 1
        assert "test.yaml" in violations[0]

    def test_flags_automated_in_summary(self):
        data = {"summary": "This step is automated by the system."}
        violations = check_terminology_dict(data, "test.yaml")
        assert len(violations) == 1

    def test_flags_multiple_violations(self):
        data = {
            "summary": "automated process",
            "stages": [{"does": "automation of tasks"}],
        }
        violations = check_terminology_dict(data, "test.yaml")
        assert len(violations) == 2

    def test_does_not_flag_ai_agent(self):
        data = {"summary": "An AI agent handles this stage."}
        assert check_terminology_dict(data, "test.yaml") == []

    def test_violation_includes_field_path(self):
        data = {"stages": [{"agentic": {"does": "automation here"}}]}
        violations = check_terminology_dict(data, "test.yaml")
        assert any("stages" in v for v in violations)
