@EPMCDMETST-81139
Feature: Bring src/lh_extractor.py under test coverage

  @EPMCDMETST-81139
  Scenario: Coverage reports reflect lh_extractor.py
    Given the pytest coverage configuration
    When src/lh_extractor.py is not omitted
    Then coverage reports reflect its coverage

  @EPMCDMETST-81139
  Scenario: Key functions and logic are covered by tests
    Given the lh_extractor module
    When the test file for lh_extractor is present
    Then key functions and logic are covered

  @EPMCDMETST-81139
  Scenario: lh_extractor.py meets minimum coverage requirements
    Given the coverage threshold is 80 percent
    When the lh_extractor test file is examined
    Then lh_extractor.py meets minimum coverage requirements
