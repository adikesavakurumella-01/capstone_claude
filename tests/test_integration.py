"""End-to-end integration tests: fixture .docx → pipeline → validated YAML."""

import subprocess
import sys

import docx
import pytest
import yaml

from src.generator import generate
from src.ingestion import DocxReader
from src.models import AIFit
from src.transformer import transform
from src.validator import check_terminology, validate_all


@pytest.fixture(scope="module")
def classified_docx_path(tmp_path_factory):
    """Fixture .docx whose activities carry ai_fit classification in the raw dict."""
    tmp = tmp_path_factory.mktemp("integration")
    path = tmp / "pipeline.docx"
    d = docx.Document()
    d.add_heading("Life and Health Library", level=1)
    d.add_paragraph("Comprehensive L&H process library.")
    d.add_heading("Claims Processing", level=2)
    d.add_paragraph("Handle all insurance claims.")
    d.add_heading("Initial Triage", level=3)
    d.add_paragraph("Sort and prioritise incoming claims.")
    d.add_heading("Acknowledge Receipt", level=4)
    d.add_paragraph("Send confirmation to claimant.")
    d.add_heading("Validate Documents", level=4)
    d.add_paragraph("Check completeness of submitted documents.")
    d.add_heading("Underwriting", level=2)
    d.add_paragraph("Assess and price risk.")
    d.add_heading("Risk Evaluation", level=3)
    d.add_paragraph("Evaluate applicant risk profile.")
    d.add_heading("Review Application", level=4)
    d.add_paragraph("Review the submitted application form.")
    d.save(str(path))
    return path


def _inject_ai_fit(raw: dict) -> dict:
    """Fill ai_fit fields so the transformer can produce a valid ProcessLibrary."""
    for proc in raw["processes"]:
        for step in proc["steps"]:
            for act in step["activities"]:
                act["ai_fit"] = AIFit.agent_assisted.value
                act["ai_fit_rationale"] = "Partially automatable with agent assistance"
                act["ai_fit_boundary"] = "Requires human review for edge cases"
    return raw


class TestFullPipeline:
    def test_pipeline_produces_correct_process_count(self, classified_docx_path, tmp_path):
        raw = DocxReader(classified_docx_path).extract()
        raw = _inject_ai_fit(raw)
        library = transform(raw)
        written = generate(library, tmp_path)
        assert len(written) == 2  # Claims Processing + Underwriting

    def test_pipeline_produces_correct_activity_counts(self, classified_docx_path, tmp_path):
        raw = DocxReader(classified_docx_path).extract()
        raw = _inject_ai_fit(raw)
        library = transform(raw)
        generate(library, tmp_path)

        claims_yaml = tmp_path / "claims-processing.yaml"
        assert claims_yaml.exists()
        data = yaml.safe_load(claims_yaml.read_text(encoding="utf-8"))
        assert len(data["steps"][0]["activities"]) == 2

    def test_generated_yamls_pass_validate_all(self, classified_docx_path, tmp_path):
        raw = _inject_ai_fit(DocxReader(classified_docx_path).extract())
        generate(transform(raw), tmp_path)
        assert validate_all(tmp_path) == []

    def test_generated_yamls_pass_check_terminology(self, classified_docx_path, tmp_path):
        raw = _inject_ai_fit(DocxReader(classified_docx_path).extract())
        library = transform(raw)
        generate(library, tmp_path)
        assert check_terminology(library) == []

    def test_protected_file_guard_via_pipeline(self, tmp_path):
        raw = {
            "name": "Lib", "description": "d",
            "processes": [{
                "id": "P-01", "name": "Product Development And Pricing",
                "objective": "o",
                "steps": [{
                    "id": "S-01", "name": "Step", "description": "d",
                    "activities": [{
                        "id": "A-01", "name": "Act", "description": "d",
                        "stakeholders": None, "systems": None, "decisions": None,
                        "inputs_outputs": None, "key_controls": None,
                        "ai_fit": "human_led",
                        "ai_fit_rationale": "Requires human judgment",
                        "ai_fit_boundary": "All decisions",
                    }],
                }],
            }],
        }
        library = transform(raw)
        with pytest.raises(ValueError, match="PROTECTED_FILES"):
            generate(library, tmp_path)


class TestCLISubprocesses:
    def test_run_pipeline_subprocess_exits_nonzero_without_ai_fit(
        self, classified_docx_path, tmp_path
    ):
        # Without ai_fit injection the transformer raises ValueError → exit 1
        result = subprocess.run(
            [sys.executable, "run_pipeline.py",
             "--source-doc", str(classified_docx_path),
             "--output-dir", str(tmp_path)],
            capture_output=True, text=True,
        )
        assert result.returncode == 1
        assert "Error:" in result.stderr

    def test_validate_yaml_subprocess_exits_zero_on_clean_output(
        self, classified_docx_path, tmp_path
    ):
        raw = _inject_ai_fit(DocxReader(classified_docx_path).extract())
        generate(transform(raw), tmp_path)

        result = subprocess.run(
            [sys.executable, "validate_yaml.py", "--output-dir", str(tmp_path)],
            capture_output=True, text=True,
        )
        assert result.returncode == 0
        assert "All checks passed" in result.stdout

    def test_validate_yaml_subprocess_exits_one_on_violation(self, tmp_path):
        (tmp_path / "bad.yaml").write_text(
            "name: X\nobjective: o\nsteps:\n  - name: S\n    activities:\n      - name: A\n",
            encoding="utf-8",
        )
        result = subprocess.run(
            [sys.executable, "validate_yaml.py", "--output-dir", str(tmp_path)],
            capture_output=True, text=True,
        )
        assert result.returncode == 1
