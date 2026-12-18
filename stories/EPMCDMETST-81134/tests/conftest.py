"""Shared fixtures for EPMCDMETST-81134 test suite."""
from __future__ import annotations

import tempfile
from pathlib import Path

import pytest


@pytest.fixture
def tmp_output_dir(tmp_path: Path) -> Path:
    out = tmp_path / "output"
    out.mkdir()
    return out


@pytest.fixture
def sample_activities() -> list[dict]:
    return [
        {
            "name": "Collect application",
            "description": "Gather applicant data",
            "automation_level": "Fully automated",
            "ai_candidate": "Yes — extracts fields from forms",
            "notes": "CRM; Policy Admin System. Some notes.",
        },
        {
            "name": "Underwrite risk",
            "description": "Assess risk level",
            "automation_level": "Semi-automated",
            "ai_candidate": "Yes — scores risk factors",
            "notes": "Underwriting Engine.",
        },
        {
            "name": "Sign policy",
            "description": "Customer wet signature",
            "automation_level": "Manual",
            "ai_candidate": "No — legal requirement",
            "notes": "",
        },
    ]
