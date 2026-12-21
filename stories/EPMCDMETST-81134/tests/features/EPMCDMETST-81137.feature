@EPMCDMETST-81137
Feature: Web UI for pipeline interaction

  @EPMCDMETST-81137
  Scenario: Uploading a .docx via the web UI is accepted
    Given a user accesses the web UI
    When they upload a .docx via the API
    Then the file is accepted and processed

  @EPMCDMETST-81137
  Scenario: Pipeline runs are listed with status and timestamps
    Given completed pipeline runs exist in the system
    When a user views the UI homepage
    Then runs are listed with status and timestamps

  @EPMCDMETST-81137
  Scenario: A YAML output file can be downloaded
    Given a completed run with output files
    When a user requests a file download
    Then the file is provided for download
