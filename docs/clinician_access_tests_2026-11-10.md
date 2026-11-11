# Clinician access tests — 10 November 2026

## Scope

The checks used synthetic patient data. The prototype uses HTTP Basic authentication and bcrypt password hashes. Basic authentication requires HTTPS outside a local demonstration; it does not encrypt credentials on its own.

## Automated tests

- `python -m pytest tests/test_auth.py tests/test_clinician_authentication.py -v`: **9 passed**. These tests covered password hashing, verification and function-level clinician authentication with a temporary database.
- `python -m pytest tests/test_clinician_patients.py -v`: **4 passed**, with one testing-library deprecation warning. HTTP tests with a temporary database checked unauthenticated and incorrect-password rejection, and that each of two clinicians received only their assigned test patient.
- `python -m pytest tests/test_clinician_alerts.py -v`: **4 passed**, with the same warning. HTTP tests with a temporary database checked unauthenticated and incorrect-password rejection, and that each clinician received only their own test alert.

The warning stated that the installed Starlette test client usage of httpx is deprecated and suggested httpx2. It remains to be reviewed; it did not cause these tests to fail. Patient reassignment behaviour has not been tested.

## Live local checks

- `GET /clinician/patients` without credentials returned 401. CL001 and CL003 each received 200 and a synthetic patient list when authenticated. The complete live lists were not independently compared against all assignments.
- `GET /clinician/alerts` without credentials returned 401. CL003 received 200 and the stored open alert `ALERT-TEST-20261110-001` for P001, including its timestamp and vitals.
- The subsequent response, reported after switching to CL001, returned 200 and an empty alert list. The screenshot did not itself identify the authenticated clinician.

A demonstration credential was exposed in a screenshot containing a Basic Authorization header. The CL003 demonstration password was subsequently reset and the new password was verified against its stored hash. Passwords and Authorization headers must not be included in evidence screenshots.

## Limitations

These checks provide partial evidence for R4, R5 and R6. A clinician dashboard and notification delivery, acknowledgement, broader history retrieval, and comprehensive security controls remain unfinished. The existing `/predict` and `/readings` routes are not protected by clinician authentication. No claim is made that the system is suitable for real patient data. The historical-alert policy after patient reassignment remains unresolved.

## AI assistance

Codex suggested the authentication and endpoint code, tests and manual checks, and drafted this record from the reported outputs. I entered the code, created demonstration accounts, ran the tests and checked the results. Codex also guided the password reset after the credential appeared in a screenshot.
