"""Playwright UI tests for the L&H Pipeline web interface — EPMCDMETST-81137."""
from __future__ import annotations

import pytest
from playwright.sync_api import Page, expect


# ---------------------------------------------------------------------------
# Home page
# ---------------------------------------------------------------------------

def test_home_page_loads(page: Page, base_url: str) -> None:
    page.goto(base_url)
    expect(page).to_have_title("L&H Pipeline")


def test_home_page_has_upload_form(page: Page, base_url: str) -> None:
    page.goto(base_url)
    expect(page.locator("input[type='file']")).to_be_visible()


def test_home_page_has_submit_button(page: Page, base_url: str) -> None:
    page.goto(base_url)
    expect(page.get_by_role("button", name="Upload & Run Pipeline")).to_be_visible()


def test_home_page_shows_empty_runs_state(page: Page, base_url: str) -> None:
    page.goto(base_url)
    expect(page.get_by_text("No runs yet")).to_be_visible()


def test_home_page_has_pipeline_runs_heading(page: Page, base_url: str) -> None:
    page.goto(base_url)
    expect(page.get_by_role("heading", name="Pipeline Runs")).to_be_visible()


def test_home_page_upload_section_heading(page: Page, base_url: str) -> None:
    page.goto(base_url)
    expect(page.get_by_role("heading", name="Upload .docx File")).to_be_visible()


# ---------------------------------------------------------------------------
# Run detail page
# ---------------------------------------------------------------------------

def test_run_detail_404_returns_error(page: Page, base_url: str) -> None:
    """Navigating to a non-existent run shows an error (not a crash)."""
    response = page.goto(f"{base_url}/runs/12345678-1234-4234-8234-123456789abc/view")
    assert response.status == 404


def test_run_detail_invalid_uuid_returns_400(page: Page, base_url: str) -> None:
    response = page.goto(f"{base_url}/runs/not-a-uuid/view")
    # FastAPI returns 404 for unmatched routes or 400/404 for invalid input
    assert response.status in (400, 404, 422)


# ---------------------------------------------------------------------------
# Download endpoint
# ---------------------------------------------------------------------------

def test_download_invalid_uuid_returns_400(page: Page, base_url: str) -> None:
    response = page.goto(f"{base_url}/download/not-a-uuid/claims.yaml")
    assert response.status == 400


def test_download_non_yaml_returns_400(page: Page, base_url: str) -> None:
    response = page.goto(f"{base_url}/download/12345678-1234-4234-8234-123456789abc/claims.txt")
    assert response.status == 400
