@EPMCDMETST-81138
Feature: Duplicate-ID detection in YAML validation

  @EPMCDMETST-81138
  Scenario: Duplicate IDs are detected and reported
    Given a set of YAML files with duplicate stage IDs
    When the validator runs
    Then any duplicate IDs are detected and reported

  @EPMCDMETST-81138
  Scenario: Unique IDs pass validation without errors
    Given a YAML file with unique IDs
    When the validator runs
    Then no duplicate-ID errors are reported

  @EPMCDMETST-81138
  Scenario: A YAML file with duplicate IDs is flagged
    Given a YAML file with duplicate IDs
    When the validator runs
    Then the error is flagged in the validation report
