import pytest
import docx

from src.models import Activity, AIFit, Process, ProcessLibrary, Step


@pytest.fixture(scope="session")
def minimal_activity():
    return Activity(
        id="A-01",
        name="Review Claim",
        description="Review the submitted claim",
        ai_fit=AIFit.ai_agent,
        ai_fit_rationale="Fully automatable with an LLM",
        ai_fit_boundary="Applies only to structured claim data",
    )


@pytest.fixture(scope="session")
def minimal_process(minimal_activity):
    step = Step(
        id="S-01",
        name="Triage",
        description="Initial triage of incoming claims",
        activities=[minimal_activity],
    )
    return Process(
        id="P-01",
        name="Claims Processing",
        objective="Process insurance claims efficiently",
        steps=[step],
    )


@pytest.fixture(scope="session")
def minimal_library(minimal_process):
    return ProcessLibrary(
        name="Test Library",
        description="A minimal test process library",
        processes=[minimal_process],
    )


@pytest.fixture(scope="session")
def sample_raw_dict():
    return {
        "name": "Test Library",
        "description": "Library description",
        "processes": [
            {
                "id": "P-01",
                "name": "Claims Processing",
                "objective": "Process claims efficiently",
                "steps": [
                    {
                        "id": "P-01-S-01",
                        "name": "Triage",
                        "description": "Initial triage",
                        "activities": [
                            {
                                "id": "P-01-S-01-A-01",
                                "name": "Review Claim",
                                "description": "Review the submitted claim",
                                "stakeholders": None,
                                "systems": None,
                                "decisions": None,
                                "inputs_outputs": None,
                                "key_controls": None,
                                "ai_fit": "ai_agent",
                                "ai_fit_rationale": "Fully automatable with an LLM",
                                "ai_fit_boundary": "Structured data only",
                            }
                        ],
                    }
                ],
            }
        ],
    }


@pytest.fixture(scope="session")
def fixture_docx_path(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("docx")
    path = tmp / "fixture.docx"
    d = docx.Document()
    d.add_heading("Test Library", level=1)
    d.add_paragraph("Library description.")
    d.add_heading("Claims Processing", level=2)
    d.add_paragraph("Process claims efficiently.")
    d.add_heading("Triage", level=3)
    d.add_paragraph("Initial triage step.")
    d.add_heading("Review Claim", level=4)
    d.add_paragraph("Review the submitted claim.")
    d.add_heading("Assess Coverage", level=4)
    d.add_paragraph("Assess policy coverage.")
    d.add_heading("Underwriting", level=2)
    d.add_paragraph("Underwriting objective.")
    d.add_heading("Risk Assessment", level=3)
    d.add_paragraph("Assess risk level.")
    d.add_heading("Evaluate Risk", level=4)
    d.add_paragraph("Evaluate the risk profile.")
    d.save(str(path))
    return path
