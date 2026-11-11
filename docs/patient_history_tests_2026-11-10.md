# Patient history tests — 10 November 2026

## Scope

These checks used synthetic patient profiles and readings. The clinician history endpoint returns readings and linked alert status in measurement-time order for a patient assigned to the authenticated clinician.

## Automated tests

Command: `python -m pytest tests/test_patient_history.py -v`

Result: **4 passed in 17.20 seconds**, with one testing-library deprecation warning. The tests used a temporary SQLite database and test-only passwords.

- An unauthenticated request returned 401.
- The assigned clinician received two readings in measurement-time order, including the linked open alert on the Critical reading.
- A different clinician received 404 for the patient's history.
- An unknown patient returned 404.

The warning stated that the installed Starlette test client usage of httpx is deprecated and suggested httpx2. It remains to be reviewed and did not cause the tests to fail.

## Live local checks

Using the project database and Swagger UI:

- A request for P001's history without credentials returned 401.
- CL003, the assigned clinician, received 200 and P001's history. The visible response included the Critical reading `ALERT-TEST-20261110-001`, its open alert and a later Normal reading.
- A subsequent request for P001 after switching to CL001 returned 404. The screenshot showed the response but did not itself identify the signed-in clinician.

## Limitations

These checks are partial evidence for R5 and R6. They do not establish complete security or a finished dashboard. The policy for historical alerts when a patient is reassigned remains unresolved. The live screenshot showed part of the history and was not a full independent comparison of all stored rows. No real patient data was used.

## AI assistance

Codex suggested the history endpoint and tests, guided the manual checks and drafted this record from my reported results. I entered the code, ran the tests and checked the displayed responses.
