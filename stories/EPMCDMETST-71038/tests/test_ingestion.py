import docx
import pytest

from src.ingestion import DocxReader, IngestionError


class TestDocxReaderHappyPath:
    def test_extracts_correct_process_count(self, fixture_docx_path):
        result = DocxReader(fixture_docx_path).extract()
        assert len(result["processes"]) == 2

    def test_extracts_correct_step_count(self, fixture_docx_path):
        result = DocxReader(fixture_docx_path).extract()
        assert len(result["processes"][0]["steps"]) == 1

    def test_extracts_correct_activity_count(self, fixture_docx_path):
        result = DocxReader(fixture_docx_path).extract()
        # first process / first step has 2 activities (Review Claim + Assess Coverage)
        assert len(result["processes"][0]["steps"][0]["activities"]) == 2

    def test_result_has_required_keys(self, fixture_docx_path):
        result = DocxReader(fixture_docx_path).extract()
        assert set(result.keys()) == {"name", "description", "processes"}

    def test_library_name_matches_heading(self, fixture_docx_path):
        result = DocxReader(fixture_docx_path).extract()
        assert result["name"] == "Test Library"

    def test_activity_optional_fields_default_to_none(self, fixture_docx_path):
        result = DocxReader(fixture_docx_path).extract()
        act = result["processes"][0]["steps"][0]["activities"][0]
        for field in ("stakeholders", "systems", "decisions", "inputs_outputs", "key_controls"):
            assert act[field] is None

    def test_activity_ai_fit_defaults_to_none(self, fixture_docx_path):
        result = DocxReader(fixture_docx_path).extract()
        act = result["processes"][0]["steps"][0]["activities"][0]
        assert act["ai_fit"] is None


class TestDocxReaderErrors:
    def test_raises_ingestion_error_no_processes(self, tmp_path):
        path = tmp_path / "empty.docx"
        d = docx.Document()
        d.add_heading("Library With No Processes", level=1)
        d.save(str(path))

        with pytest.raises(IngestionError, match="No processes found"):
            DocxReader(path).extract()

    def test_raises_ingestion_error_no_activities(self, tmp_path):
        path = tmp_path / "no_activities.docx"
        d = docx.Document()
        d.add_heading("Library", level=1)
        d.add_heading("Process One", level=2)
        d.add_heading("Step One", level=3)
        # No Heading 4 — step has no activities
        d.save(str(path))

        with pytest.raises(IngestionError, match="no activities"):
            DocxReader(path).extract()

    def test_error_message_identifies_offending_heading(self, tmp_path):
        path = tmp_path / "bad.docx"
        d = docx.Document()
        d.add_heading("Library", level=1)
        d.add_heading("My Special Process", level=2)
        d.add_heading("My Special Step", level=3)
        d.save(str(path))

        with pytest.raises(IngestionError) as exc_info:
            DocxReader(path).extract()
        assert "My Special Step" in str(exc_info.value)

    def test_raises_ingestion_error_not_bare_exception(self, tmp_path):
        path = tmp_path / "empty2.docx"
        d = docx.Document()
        d.save(str(path))

        with pytest.raises(IngestionError):
            DocxReader(path).extract()
