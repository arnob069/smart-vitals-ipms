# API-related automated tests — 9 November 2026

## Scope

These tests use synthetic inputs. They check selected validation and model behaviour; they do not demonstrate completion of the whole application.

## Future timestamp boundary

Command:

```text
python -m pytest tests/test_future_timestamp.py -v
```

Result: 2 passed.

The tests use a fixed receipt time and simulated storage:

- A measurement exactly five minutes ahead is accepted.
- A measurement five minutes and one microsecond ahead is rejected with 422, and the simulated storage function is not called.

These are function-level tests, not live HTTP or SQLite tests. The separate manual test record describes live checks at approximately two and six minutes ahead.

## Reading identifiers

Command:

```text
python -m pytest tests/test_reading_identifiers.py -v
```

Result after the fix: 3 passed.

The tests confirm that surrounding spaces are removed from event and patient IDs, and that whitespace-only IDs are rejected during input validation.

Before the fix, all three tests failed: spaces remained in the IDs and whitespace-only values were accepted. The deprecated `Field` configuration also produced two warnings. After the fix, the combined identifier and timestamp test run reported 5 passed without those warnings.

## Existing saved-model tests

Command:

```text
python -m pytest tests/test_model.py -v
```

Result: 2 passed.

The existing tests checked that the saved model returns a known label and handles a missing reading. These tests do not establish clinical validity or complete model evaluation.

## Limitations

The seven passing tests above are not the full project test suite. They do not establish complete ingestion, alerting, access control, history retrieval, dashboard functionality, or full R9 reliability.

## AI assistance

Codex suggested the test files and the identifier-validation fix. I created the files, updated the application code, ran the commands and checked the results. The initial identifier-test failures and subsequent passing results were observed in the terminal.
