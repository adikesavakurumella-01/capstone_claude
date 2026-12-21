@EPMCDMETST-81136
Feature: SQLite run history for pipeline executions

  @EPMCDMETST-81136
  Scenario: Run details are stored in SQLite after completion
    Given a pipeline execution
    When the run completes
    Then the run details are stored in SQLite

  @EPMCDMETST-81136
  Scenario: Run history lists all runs with timestamps and statuses
    Given multiple pipeline runs
    When a user queries run history
    Then all relevant runs are listed with timestamps and statuses

  @EPMCDMETST-81136
  Scenario: Stored run parameters and results are retrievable
    Given a stored run
    When a user requests details
    Then the run parameters and results are retrievable
