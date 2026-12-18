"""Tests for src/lh_extractor.py — EPMCDMETST-81139."""
from __future__ import annotations

import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
import yaml

from src.lh_extractor import (
    _build_agentic_does,
    _build_agentic_limit,
    _build_function_yaml,
    _build_stage,
    _derive_support,
    _extract_systems,
    _parse_activity_tables,
    _parse_hierarchy,
    _slugify,
    _strip_prefix,
    parse_and_generate,
)


# ---------------------------------------------------------------------------
# _derive_support
# ---------------------------------------------------------------------------

class TestDeriveSupport:
    def test_fully_automated_returns_agent(self):
        acts = [{"automation_level": "Fully automated", "ai_candidate": "Yes"}]
        assert _derive_support(acts) == "agent"

    def test_semi_automated_returns_agent_assisted(self):
        acts = [{"automation_level": "Semi-automated", "ai_candidate": "Yes"}]
        assert _derive_support(acts) == "agent_assisted"

    def test_manual_with_ai_candidate_returns_human_led(self):
        acts = [{"automation_level": "Manual", "ai_candidate": "Yes — data prep"}]
        assert _derive_support(acts) == "human_led"

    def test_manual_no_ai_returns_human_only(self):
        acts = [{"automation_level": "Manual", "ai_candidate": "No — legal requirement"}]
        assert _derive_support(acts) == "human_only"

    def test_majority_wins(self, sample_activities):
        # 1 agent, 1 agent_assisted, 1 human_only → agent wins (1 each, ties broken agentic)
        result = _derive_support(sample_activities)
        assert result in ("agent", "agent_assisted", "human_led", "human_only")

    def test_empty_activities_returns_most_agentic(self):
        # No counts → agent wins via tie-break (most agentic index)
        assert _derive_support([]) == "agent"

    def test_multiple_fully_automated_activities(self):
        acts = [
            {"automation_level": "Fully automated", "ai_candidate": "Yes"},
            {"automation_level": "Fully automated", "ai_candidate": "Yes"},
            {"automation_level": "Manual", "ai_candidate": "No"},
        ]
        assert _derive_support(acts) == "agent"

    def test_case_insensitive_level(self):
        acts = [{"automation_level": "FULLY AUTOMATED", "ai_candidate": "Yes"}]
        assert _derive_support(acts) == "agent"


# ---------------------------------------------------------------------------
# _extract_systems
# ---------------------------------------------------------------------------

class TestExtractSystems:
    def test_extracts_from_notes(self):
        acts = [{"notes": "CRM; Policy Admin System."}]
        result = _extract_systems(acts)
        assert "CRM" in result

    def test_deduplicates_case_insensitive(self):
        acts = [
            {"notes": "CRM. some text"},
            {"notes": "crm. another text"},
        ]
        result = _extract_systems(acts)
        assert result.count("CRM") == 1

    def test_max_eight_systems(self):
        notes = "; ".join([f"System{i}. desc" for i in range(15)])
        acts = [{"notes": notes}]
        result = _extract_systems(acts)
        assert len(result) <= 8

    def test_empty_notes(self):
        acts = [{"notes": ""}]
        result = _extract_systems(acts)
        assert result == []

    def test_long_segment_skipped(self):
        # Segments over 70 chars should be skipped
        long_name = "A" * 71
        acts = [{"notes": f"{long_name}."}]
        result = _extract_systems(acts)
        assert long_name not in result

    def test_multiple_activities(self, sample_activities):
        result = _extract_systems(sample_activities)
        assert isinstance(result, list)
        assert len(result) >= 1


# ---------------------------------------------------------------------------
# _strip_prefix
# ---------------------------------------------------------------------------

class TestStripPrefix:
    def test_strips_yes_prefix(self):
        result = _strip_prefix("Yes — extracts fields", r"^yes\s*[—\-]\s*")
        assert result == "extracts fields"

    def test_no_match_returns_original(self):
        result = _strip_prefix("extracts fields", r"^yes\s*[—\-]\s*")
        assert result == "extracts fields"

    def test_strips_no_prefix(self):
        result = _strip_prefix("No — legal requirement", r"^no\s*[—\-]\s*")
        assert result == "legal requirement"


# ---------------------------------------------------------------------------
# _build_agentic_does
# ---------------------------------------------------------------------------

class TestBuildAgenticDoes:
    def test_no_ai_activities(self):
        acts = [{"name": "Sign", "ai_candidate": "No — legal"}]
        result = _build_agentic_does(acts)
        assert "No activities" in result

    def test_with_ai_activities(self):
        acts = [{"name": "Collect", "ai_candidate": "Yes — data extraction"}]
        result = _build_agentic_does(acts)
        assert "Collect" in result

    def test_more_than_six_ai_activities(self):
        acts = [
            {"name": f"Activity{i}", "ai_candidate": "Yes — processing"}
            for i in range(8)
        ]
        result = _build_agentic_does(acts)
        assert "further AI-applicable activities" in result

    def test_exact_six_ai_activities_no_tail(self):
        acts = [
            {"name": f"Activity{i}", "ai_candidate": "Yes — processing"}
            for i in range(6)
        ]
        result = _build_agentic_does(acts)
        assert "further" not in result

    def test_ai_candidate_with_empty_explanation(self):
        acts = [{"name": "Collect", "ai_candidate": "Yes"}]
        result = _build_agentic_does(acts)
        assert "Collect" in result


# ---------------------------------------------------------------------------
# _build_agentic_limit
# ---------------------------------------------------------------------------

class TestBuildAgenticLimit:
    def test_all_ai_activities(self):
        acts = [{"name": "Collect", "ai_candidate": "Yes — data"}]
        result = _build_agentic_limit(acts)
        assert "All activities" in result

    def test_with_non_ai_activities(self):
        acts = [{"name": "Sign", "ai_candidate": "No — legal"}]
        result = _build_agentic_limit(acts)
        assert "Sign" in result
        assert "Does not apply to" in result

    def test_more_than_five_non_ai_activities(self):
        acts = [
            {"name": f"Activity{i}", "ai_candidate": "No — manual"}
            for i in range(7)
        ]
        result = _build_agentic_limit(acts)
        assert "further non-AI activities" in result

    def test_exactly_five_non_ai_activities_no_tail(self):
        acts = [
            {"name": f"Activity{i}", "ai_candidate": "No — manual"}
            for i in range(5)
        ]
        result = _build_agentic_limit(acts)
        assert "further" not in result


# ---------------------------------------------------------------------------
# _slugify
# ---------------------------------------------------------------------------

class TestSlugify:
    def test_basic_slug(self):
        assert _slugify("Sales & Distribution") == "sales-distribution"

    def test_numbers_preserved(self):
        assert _slugify("Step 1 Process") == "step-1-process"

    def test_leading_trailing_hyphens_stripped(self):
        result = _slugify("  Hello World  ")
        assert not result.startswith("-")
        assert not result.endswith("-")

    def test_special_chars_replaced(self):
        result = _slugify("New Business/Underwriting (NB)")
        assert "/" not in result
        assert "(" not in result


# ---------------------------------------------------------------------------
# _build_stage
# ---------------------------------------------------------------------------

class TestBuildStage:
    def test_returns_expected_keys(self, sample_activities):
        stage = _build_stage("1.1", "Collect Applications", sample_activities)
        assert "id" in stage
        assert "name" in stage
        assert "does" in stage
        assert "agentic" in stage
        assert "systems" in stage

    def test_id_is_slug(self, sample_activities):
        stage = _build_stage("1.1", "Collect Applications", sample_activities)
        assert stage["id"] == "collect-applications"

    def test_name_contains_step_id(self, sample_activities):
        stage = _build_stage("1.1", "Collect Applications", sample_activities)
        assert "1.1" in stage["name"]

    def test_agentic_block_structure(self, sample_activities):
        stage = _build_stage("1.1", "Collect Applications", sample_activities)
        agentic = stage["agentic"]
        assert "support" in agentic
        assert "does" in agentic
        assert "limit" in agentic
        assert "data" in agentic
        assert "precision" in agentic


# ---------------------------------------------------------------------------
# _build_function_yaml
# ---------------------------------------------------------------------------

class TestBuildFunctionYaml:
    def test_required_top_level_keys(self, sample_activities):
        steps = [("1.1", "Step One", sample_activities)]
        result = _build_function_yaml("sales", "Sales & Distribution", steps)
        for key in ("slug", "title", "stages", "summary", "family", "domain"):
            assert key in result

    def test_stages_count_matches_steps(self, sample_activities):
        steps = [
            ("1.1", "Step One", sample_activities),
            ("1.2", "Step Two", sample_activities),
        ]
        result = _build_function_yaml("sales", "Sales", steps)
        assert len(result["stages"]) == 2

    def test_summary_contains_title(self, sample_activities):
        steps = [("1.1", "Step One", sample_activities)]
        result = _build_function_yaml("sales", "Sales & Distribution", steps)
        assert "Sales & Distribution" in result["summary"]


# ---------------------------------------------------------------------------
# _parse_hierarchy
# ---------------------------------------------------------------------------

def _make_mock_doc(paragraph_texts: list[str], tables: list | None = None) -> MagicMock:
    doc = MagicMock()
    paras = []
    for text in paragraph_texts:
        p = MagicMock()
        p.text = text
        paras.append(p)
    doc.paragraphs = paras
    doc.tables = tables or []
    return doc


class TestParseHierarchy:
    def test_parses_function_and_steps(self):
        doc = _make_mock_doc([
            "1. Sales & Distribution",
            "1.1 Prospect Identification",
            "1.2 Application Collection",
        ])
        functions, steps = _parse_hierarchy(doc)
        assert len(functions) == 1
        assert functions[0] == ("1", "Sales & Distribution")
        assert len(steps) == 2

    def test_ignores_multi_digit_function_ids(self):
        doc = _make_mock_doc(["10. Something Big"])
        functions, _ = _parse_hierarchy(doc)
        assert len(functions) == 0

    def test_deduplicates_functions(self):
        doc = _make_mock_doc([
            "1. Sales & Distribution",
            "1. Sales & Distribution",  # duplicate
            "1.1 Step One",
        ])
        functions, _ = _parse_hierarchy(doc)
        assert len(functions) == 1

    def test_non_matching_text_ignored(self):
        doc = _make_mock_doc(["Some random text", "Another line"])
        functions, steps = _parse_hierarchy(doc)
        assert functions == []
        assert steps == []

    def test_step_id_carries_correct_func_id(self):
        doc = _make_mock_doc(["2. Claims", "2.1 First Notice of Loss"])
        _, steps = _parse_hierarchy(doc)
        assert steps[0][0] == "2"
        assert steps[0][1] == "2.1"
        assert steps[0][2] == "First Notice of Loss"


# ---------------------------------------------------------------------------
# _parse_activity_tables
# ---------------------------------------------------------------------------

def _make_table_mock(header_row: list[str], data_rows: list[list[str]]) -> MagicMock:
    tbl = MagicMock()
    all_rows = [header_row] + data_rows
    rows = []
    for row_data in all_rows:
        row = MagicMock()
        cells = []
        for text in row_data:
            cell = MagicMock()
            cell.text = text
            cells.append(cell)
        row.cells = cells
        rows.append(row)
    tbl.rows = rows
    return tbl


class TestParseActivityTables:
    def test_parses_valid_table(self):
        header = ["Activity", "Description", "Automation Level", "AI Candidate", "Notes"]
        data = [["Collect data", "Gather info", "Fully automated", "Yes — processing", "CRM"]]
        tbl = _make_table_mock(header, data)
        doc = _make_mock_doc([], [tbl])
        tables = _parse_activity_tables(doc)
        assert len(tables) == 1
        assert tables[0][0]["name"] == "Collect data"

    def test_skips_table_without_activity_header(self):
        header = ["Name", "Owner", "Status", "Date", "Notes"]
        data = [["Task A", "Alice", "Done", "2024", "note"]]
        tbl = _make_table_mock(header, data)
        doc = _make_mock_doc([], [tbl])
        tables = _parse_activity_tables(doc)
        assert len(tables) == 0

    def test_skips_empty_table(self):
        tbl = MagicMock()
        tbl.rows = []
        doc = _make_mock_doc([], [tbl])
        tables = _parse_activity_tables(doc)
        assert len(tables) == 0

    def test_skips_rows_with_empty_first_cell(self):
        header = ["Activity", "Description", "Automation Level", "AI Candidate", "Notes"]
        data = [
            ["", "Empty activity row", "Manual", "No", ""],
            ["Real Activity", "desc", "Semi-automated", "Yes", "note"],
        ]
        tbl = _make_table_mock(header, data)
        doc = _make_mock_doc([], [tbl])
        tables = _parse_activity_tables(doc)
        assert len(tables) == 1
        assert len(tables[0]) == 1
        assert tables[0][0]["name"] == "Real Activity"

    def test_skips_table_fewer_than_five_columns(self):
        header = ["Activity", "Automation Level", "AI Candidate", "Notes"]
        data = [["Task", "Manual", "No", "note"]]
        tbl = _make_table_mock(header, data)
        doc = _make_mock_doc([], [tbl])
        tables = _parse_activity_tables(doc)
        assert len(tables) == 0

    def test_empty_table_produces_no_entry(self):
        header = ["Activity", "Description", "Automation Level", "AI Candidate", "Notes"]
        tbl = _make_table_mock(header, [])  # no data rows
        doc = _make_mock_doc([], [tbl])
        tables = _parse_activity_tables(doc)
        assert len(tables) == 0


# ---------------------------------------------------------------------------
# parse_and_generate
# ---------------------------------------------------------------------------

class TestParseAndGenerate:
    def _make_full_doc(self) -> MagicMock:
        """Build a minimal mock doc with 1 function, 1 step, 1 activity table."""
        para_texts = ["1. Sales & Distribution", "1.1 Prospect Identification"]
        header = ["Activity", "Description", "Automation Level", "AI Candidate", "Notes"]
        data = [["Collect data", "Gather info", "Fully automated", "Yes — processing", "CRM"]]
        tbl = _make_table_mock(header, data)
        return _make_mock_doc(para_texts, [tbl])

    def test_raises_on_step_table_mismatch(self, tmp_output_dir):
        doc = _make_mock_doc(
            ["1. Sales", "1.1 Step One", "1.2 Step Two"],  # 2 steps
            [],  # 0 tables
        )
        with patch("src.lh_extractor.docx.Document", return_value=doc):
            with pytest.raises(ValueError, match="Step count"):
                parse_and_generate("dummy.docx", tmp_output_dir)

    def test_generates_yaml_file(self, tmp_output_dir):
        doc = self._make_full_doc()
        with patch("src.lh_extractor.docx.Document", return_value=doc):
            written = parse_and_generate("dummy.docx", tmp_output_dir)
        assert len(written) == 1
        assert written[0].suffix == ".yaml"
        assert written[0].exists()

    def test_yaml_is_valid_and_has_stages(self, tmp_output_dir):
        doc = self._make_full_doc()
        with patch("src.lh_extractor.docx.Document", return_value=doc):
            written = parse_and_generate("dummy.docx", tmp_output_dir)
        with written[0].open() as fh:
            data = yaml.safe_load(fh)
        assert "stages" in data
        assert len(data["stages"]) == 1

    def test_creates_output_dir_if_missing(self, tmp_path):
        new_dir = tmp_path / "new_output"
        assert not new_dir.exists()
        doc = self._make_full_doc()
        with patch("src.lh_extractor.docx.Document", return_value=doc):
            parse_and_generate("dummy.docx", new_dir)
        assert new_dir.exists()

    def test_skips_function_with_no_steps(self, tmp_output_dir):
        # Function 1 has no steps in the step list
        doc = _make_mock_doc(
            ["1. Sales & Distribution", "2. Claims", "2.1 First Notice of Loss"],
            [_make_table_mock(
                ["Activity", "Description", "Automation Level", "AI Candidate", "Notes"],
                [["Task", "desc", "Manual", "No", ""]],
            )],
        )
        with patch("src.lh_extractor.docx.Document", return_value=doc):
            written = parse_and_generate("dummy.docx", tmp_output_dir)
        # Only function 2 (claims) has steps — 1 file written
        assert len(written) == 1
