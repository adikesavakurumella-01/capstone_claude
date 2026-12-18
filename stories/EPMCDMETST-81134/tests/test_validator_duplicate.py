"""Tests for duplicate-ID detection in src/validator.py — EPMCDMETST-81138."""
from __future__ import annotations

import textwrap
from pathlib import Path

import pytest
import yaml

from src.validator import (
    _check_duplicate_ids,
    _validate_pydantic_schema,
    _validate_reference_schema,
    validate_all,
)


# ---------------------------------------------------------------------------
# _check_duplicate_ids (unit)
# ---------------------------------------------------------------------------

class TestCheckDuplicateIds:
    def test_no_duplicates_returns_empty(self):
        items = [{"id": "a"}, {"id": "b"}, {"id": "c"}]
        assert _check_duplicate_ids(items, "id", "steps", "test.yaml") == []

    def test_detects_duplicate(self):
        items = [{"id": "step-1"}, {"id": "step-2"}, {"id": "step-1"}]
        errors = _check_duplicate_ids(items, "id", "process 'P'", "test.yaml")
        assert len(errors) == 1
        assert "step-1" in errors[0]
        assert "index 0" in errors[0]
        assert "index 2" in errors[0]

    def test_detects_multiple_duplicates(self):
        items = [{"id": "x"}, {"id": "x"}, {"id": "y"}, {"id": "y"}]
        errors = _check_duplicate_ids(items, "id", "steps", "f.yaml")
        assert len(errors) == 2

    def test_items_without_id_field_skipped(self):
        items = [{"name": "no id"}, {"id": "step-1"}]
        errors = _check_duplicate_ids(items, "id", "steps", "f.yaml")
        assert errors == []

    def test_empty_list_returns_empty(self):
        assert _check_duplicate_ids([], "id", "steps", "f.yaml") == []

    def test_error_message_contains_file_name(self):
        items = [{"id": "dup"}, {"id": "dup"}]
        errors = _check_duplicate_ids(items, "id", "steps", "my_file.yaml")
        assert "my_file.yaml" in errors[0]

    def test_error_message_contains_context(self):
        items = [{"id": "dup"}, {"id": "dup"}]
        errors = _check_duplicate_ids(items, "id", "process 'SalesFlow'", "f.yaml")
        assert "process 'SalesFlow'" in errors[0]


# ---------------------------------------------------------------------------
# _validate_pydantic_schema — duplicate step and activity IDs
# ---------------------------------------------------------------------------

def _yaml_file(tmp_path: Path, content: str) -> Path:
    p = tmp_path / "test.yaml"
    p.write_text(textwrap.dedent(content), encoding="utf-8")
    return p


class TestPydanticSchemaDuplicateIds:
    def test_duplicate_step_ids_flagged(self, tmp_path):
        data = {
            "name": "My Process",
            "objective": "Test",
            "steps": [
                {"id": "step-1", "name": "Step One", "activities": [
                    {"id": "a1", "name": "Act", "ai_fit": "ai_agent"},
                ]},
                {"id": "step-1", "name": "Step Two", "activities": [
                    {"id": "a2", "name": "Act B", "ai_fit": "ai_agent"},
                ]},
            ],
        }
        f = _yaml_file(tmp_path, "")
        errors = _validate_pydantic_schema(f, data)
        assert any("step-1" in e and "duplicate" in e for e in errors)

    def test_duplicate_activity_ids_within_step_flagged(self, tmp_path):
        data = {
            "name": "My Process",
            "objective": "Test",
            "steps": [
                {"id": "step-1", "name": "Step One", "activities": [
                    {"id": "act-1", "name": "Act A", "ai_fit": "ai_agent"},
                    {"id": "act-1", "name": "Act B", "ai_fit": "ai_agent"},
                ]},
            ],
        }
        f = _yaml_file(tmp_path, "")
        errors = _validate_pydantic_schema(f, data)
        assert any("act-1" in e and "duplicate" in e for e in errors)

    def test_unique_ids_no_error(self, tmp_path):
        data = {
            "name": "My Process",
            "objective": "Test",
            "steps": [
                {"id": "step-1", "name": "Step One", "activities": [
                    {"id": "a1", "name": "Act", "ai_fit": "ai_agent"},
                ]},
                {"id": "step-2", "name": "Step Two", "activities": [
                    {"id": "a2", "name": "Act B", "ai_fit": "ai_agent"},
                ]},
            ],
        }
        f = _yaml_file(tmp_path, "")
        errors = _validate_pydantic_schema(f, data)
        assert not any("duplicate" in e for e in errors)

    def test_activities_across_different_steps_may_share_ids(self, tmp_path):
        # Duplicate IDs are checked per-step, not globally across steps
        data = {
            "name": "My Process",
            "objective": "Test",
            "steps": [
                {"id": "step-1", "name": "Step One", "activities": [
                    {"id": "shared-id", "name": "Act A", "ai_fit": "ai_agent"},
                ]},
                {"id": "step-2", "name": "Step Two", "activities": [
                    {"id": "shared-id", "name": "Act B", "ai_fit": "ai_agent"},
                ]},
            ],
        }
        f = _yaml_file(tmp_path, "")
        errors = _validate_pydantic_schema(f, data)
        # No duplicate-id errors (each step checked independently)
        assert not any("duplicate" in e for e in errors)


# ---------------------------------------------------------------------------
# _validate_reference_schema — duplicate stage IDs
# ---------------------------------------------------------------------------

class TestReferenceSchemaDuplicateIds:
    def test_duplicate_stage_ids_flagged(self, tmp_path):
        data = {
            "slug": "claims",
            "title": "Claims",
            "stages": [
                {"id": "intake", "name": "Intake", "agentic": {"support": "agent"}},
                {"id": "intake", "name": "Intake Duplicate", "agentic": {"support": "agent"}},
            ],
        }
        f = _yaml_file(tmp_path, "")
        errors = _validate_reference_schema(f, data)
        assert any("intake" in e and "duplicate" in e for e in errors)

    def test_unique_stage_ids_no_error(self, tmp_path):
        data = {
            "slug": "claims",
            "title": "Claims",
            "stages": [
                {"id": "intake", "name": "Intake", "agentic": {"support": "agent"}},
                {"id": "assessment", "name": "Assessment", "agentic": {"support": "human_led"}},
            ],
        }
        f = _yaml_file(tmp_path, "")
        errors = _validate_reference_schema(f, data)
        assert not any("duplicate" in e for e in errors)

    def test_stages_without_id_not_flagged(self, tmp_path):
        data = {
            "slug": "claims",
            "title": "Claims",
            "stages": [
                {"name": "Intake (no id)", "agentic": {"support": "agent"}},
                {"name": "Assessment (no id)", "agentic": {"support": "agent"}},
            ],
        }
        f = _yaml_file(tmp_path, "")
        errors = _validate_reference_schema(f, data)
        assert not any("duplicate" in e for e in errors)


# ---------------------------------------------------------------------------
# validate_all — integration check with duplicate IDs
# ---------------------------------------------------------------------------

class TestValidateAllDuplicateIds:
    def test_validate_all_flags_duplicate_stage_ids(self, tmp_path):
        content = {
            "slug": "claims",
            "title": "Claims",
            "stages": [
                {"id": "intake", "name": "Intake", "agentic": {"support": "agent"}},
                {"id": "intake", "name": "Intake 2", "agentic": {"support": "agent"}},
            ],
        }
        (tmp_path / "claims.yaml").write_text(
            yaml.dump(content, allow_unicode=True), encoding="utf-8"
        )
        errors = validate_all(tmp_path)
        assert any("duplicate" in e for e in errors)

    def test_validate_all_passes_with_unique_ids(self, tmp_path):
        content = {
            "slug": "claims",
            "title": "Claims",
            "stages": [
                {"id": "intake", "name": "Intake", "agentic": {"support": "agent"}},
                {"id": "settlement", "name": "Settlement", "agentic": {"support": "human_led"}},
            ],
        }
        (tmp_path / "claims.yaml").write_text(
            yaml.dump(content, allow_unicode=True), encoding="utf-8"
        )
        errors = validate_all(tmp_path)
        assert not any("duplicate" in e for e in errors)
