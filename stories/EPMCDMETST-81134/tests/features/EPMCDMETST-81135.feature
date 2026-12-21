@EPMCDMETST-81135
Feature: FastAPI endpoints for pipeline operations

  @EPMCDMETST-81135
  Scenario: Upload a .docx file is accepted and stored
    Given a running FastAPI server
    When a user uploads a .docx file via an endpoint
    Then the file is accepted and stored

  @EPMCDMETST-81135
  Scenario: Pipeline runs and results are generated
    Given a valid uploaded .docx
    When a user triggers the pipeline via an endpoint
    Then the pipeline runs and results are generated

  @EPMCDMETST-81135
  Scenario: Results are returned in a structured format
    Given a completed pipeline run
    When a user requests results via an endpoint
    Then the results are returned in a structured format
