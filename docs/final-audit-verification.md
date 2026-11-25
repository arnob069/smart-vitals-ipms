# Final audit verification, 25 November 2026

## P005 evidence for the presentation and report

Use the [student’s laptop rehearsal and ten screenshots](results/manual-rehearsal-2026-11-25/README.md) as the primary P005 evidence. The event IDs distinguish the earlier walkthrough, the isolated Stage 4 check and the student’s rehearsal.

| Record | What it establishes |
|---|---|
| `DEMO-P005-20261124-01` | Earlier suggested walkthrough command. No accepted response or screenshot was verified for this ID. The [18 November integration rehearsal](demo-rehearsal-2026-11-18.md) is an earlier independent test record. |
| `FINAL-P005-88` | Isolated Stage 4 browser verification. Its P005 complete reading and acknowledgement are recorded alongside the duplicate retry and before-and-after dashboard captures. [Stage 4 browser record](dashboard-verification-2026-11-25.md#browser-verification) |
| `DEMO-P005-461082ff` | Student laptop rehearsal. The saved P005 minimum was 90% and the complete 88% SpO₂ reading was classified Critical. The combined alert was acknowledged. |
| `INCOMPLETE-P005-f4c7cd77` | Same student rehearsal. The reading was missing `heart_rate`, so full-model prediction was skipped. A separate SpO₂ rule alert was created and acknowledged. |

The student’s notes report HTTP 201 for both laptop submissions. The screenshots show the stored outcomes, both acknowledgements and four historical delay flags. The laptop rehearsal did not rerun the automated suite.

## Recorded test provenance

| Result | Tested source | Publication |
|---|---|---|
| 151 passed, 0 failed, 1 Starlette TestClient `httpx` deprecation warning in 88.00 s | Clean commit `4bd97caaaa31a92cb2c14219fddc0310aa38b7c1`. | Documentation commit `7822ded3f4a4e4a211b9b6bfa1adee3d600a0f14`. [Earlier test record](missing-data-policy.md#9-evidence-and-test-results) |
| 152 passed, 0 failed, 0 skipped, 1 warning in 75.75 s | Archived Git tree `7b6287a561ba66f1b2df86bd32821d536284d1a5`. A Git tree identifies the exact set of files and contents used for the run. | `de158895ff6bd36d4226d237a2689661667b7f3e` published the redesign and Stage 4 record. Comparing the archive tree with this commit shows only documentation and screenshot changes. The later `5079d1cadc50bc64e41d3fbfccaa17182af72fb3` adds the student’s rehearsal evidence. [Stage 4 source and results](dashboard-verification-2026-11-25.md#tested-revision) |

## Windows startup and dependencies

- The verification environment used Python 3.14.4, Streamlit 1.67.0 and Altair 6.3.0. Streamlit’s installed metadata requires Altair `>=5.0.0,<7`, excluding 5.4.0 and 5.4.1. The dashboard imports Altair directly, so `requirements.txt` now declares `altair>=6.3,<7`, using the tested release as the minimum and keeping the supported major-version ceiling.
- Streamlit 1.67.0 accepts `pathlib.Path` in `st.html` and wraps local CSS in a style element. The existing `Path(__file__).with_name("smart_vitals.css")` resolves the file beside `dashboard/app.py`. [Streamlit `st.html` API](https://docs.streamlit.io/develop/api-reference/text/st.html)
- `dashboard` is an implicit namespace package. From the repository root on Windows, `python -m streamlit run dashboard/app.py --server.address 127.0.0.1` makes the project root available for imports. The isolated startup resolved `dashboard.presentation` with `PYTHONPATH` unset. The package needs no import workaround or additional file for the documented launch. [Python module invocation](https://docs.python.org/3.14/using/cmdline.html#cmdoption-m)
- `python -m pip check` found no broken dependencies in either the original environment or a fresh Python 3.14.4 virtual environment. A no-index dry run resolved against the original environment. The fresh Windows install used `pip install -r requirements.txt -c <recorded-versions>` with temporary constraints from the verified environment. The dashboard and API imported successfully with Streamlit 1.67.0 and Altair 6.3.0. This reproduces the checked versions. The repository’s requirements file leaves other versions open within its dependency ranges.

## Final-audit regression run

The tested snapshot was Git tree `c130dbbc5b676f23adae12866d6d97d182eddfae`. The 82 runtime, dependency and test files used for the checks were extracted to a temporary folder and verified byte for byte against Git. The final commit has the same files in those paths. To verify their identities from a published checkout, run `git ls-tree -r -z HEAD -- requirements.txt .streamlit app dashboard data models scripts simulator src tests` with `HEAD` at the audit commit. The SHA-256 of its raw byte output is `e423c6061c08382935d0f77cd44ca56365e6171e63153d812feb059af2882516`.

| Check | Observed result |
|---|---|
| Full `pytest` suite | **152 passed, 0 failed, 0 skipped, 0 errors, 1 warning in 88.18 seconds.** The warning was Starlette TestClient’s existing `httpx` deprecation. The Windows command used `python -m pytest -q -ra -p no:cacheprovider --basetemp <disposable-folder>`. |
| `python -m scripts.demo_check` | **10 of 10 checks passed.** Unkeyed ingestion was rejected. The feed confirmed complete and incomplete events, kept an invalid SpO₂ review item and handled the omitted-to-null retry without duplication. The rehearsal also checked clinician isolation, dashboard sign-in, the incomplete alert, receipt delay and rule-alert acknowledgement. |
| Headless Chrome 157.0.8103.79 | **Passed in 35.86 seconds**, including FastAPI and Streamlit startup. Chrome applied the teal CSS variable and sign-in gradient, masked the password, accepted a synthetic clinician sign-in, rendered an Altair chart and displayed P005’s 90% demonstration threshold. The two isolated 88% P005 events returned HTTP 201. The complete reading produced the Critical alert and the incomplete reading appeared separately with a delayed review flag. Both browser acknowledgements were confirmed through the API, and sign-out returned to the login page. |

The verification used local loopback services and isolated synthetic databases. The existing demonstration services and databases were left untouched. The prototype remains local and unvalidated for clinical use. External alert delivery and silent-sensor detection are absent. The 60-patient timing limitation remains documented. [Missing-data policy](missing-data-policy.md#9-evidence-and-test-results)
