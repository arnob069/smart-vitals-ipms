# Missing-data policy for Smart Vitals

**Status:** Partially implemented and tested

**Last updated:** 20 November 2026

**Data:** Synthetic only

## 1. Purpose and scope

This document explains how the Smart Vitals prototype handles selected
incomplete synthetic readings and identifies work that remains unfinished.

Smart Vitals is an educational prototype. It is not clinically validated
and must not be used for real patient monitoring or clinical decisions.

A single available value being checked does not mean that the whole event
has been assessed. Missing or unusual values can still represent important
information that the prototype does not fully evaluate.

## 2. Historical behaviour

On 17 November 2026, an earlier version of the API rejected a synthetic
P001 reading that had no heart-rate field and had an SpO2 value of 85.
The response was HTTP 422, and no reading or linked alert was stored.

That historical result is recorded in
`docs/missing_reading_tests_2026-11-17.md`. It describes the behaviour
at the time and should not be changed to imply that the earlier system
behaved differently.

The implementation was subsequently changed to accept and separately
store selected identifiable incomplete events.

## 3. Current handling of incomplete events

For an event with a valid event ID, known patient ID and accepted timestamp,
the API identifies missing required vital-sign values.

Required values under the prototype's assumptions are:

- Heart rate.
- SpO2.
- Systolic blood pressure.
- Diastolic blood pressure.
- Temperature.
- Glucose for a patient whose stored profile has the diabetes flag.

Glucose is treated as not applicable when the stored profile does not have
the diabetes flag. This is a prototype assumption, not general clinical
guidance.

Selected incomplete events are stored separately from complete readings.
The missing fields are recorded. The saved payload represents the validated
event, with values and timestamp normalised by the API; it should not be
described as a byte-for-byte copy of the original request.

An incomplete event does not receive a full-model prediction. Missing
required sensor measurements are not silently filled in and presented
as a complete assessment.

The protected clinician endpoint and dashboard can show stored incomplete
events for assigned patients. Access and display have been tested for
selected cases; they have not been established for every possible case.

## 4. Separate SpO2 demonstration check

When an incomplete event contains an accepted SpO2 value, the prototype
can compare it with the patient's configured SpO2 minimum:

- If the value is below the configured minimum, the system creates a
  separate rule-based SpO2 alert.
- If the value is equal to or above the minimum, this particular rule
  does not create an alert.
- If no minimum is configured, the assessment records that there is no
  configured threshold.
- If SpO2 is missing, the assessment records that SpO2 is missing.

The current assigned clinician can acknowledge an open rule-based alert from the dashboard. Acknowledgement marks the alert as seen. Repeating the action leaves the alert acknowledged.

The rule-based alert is separate from a model prediction. It does not assess
the other available vital signs. An SpO2 value at or above the configured
minimum does not mean the incomplete event is safe or fully assessed.

The values used in tests, including SpO2 85 and a threshold of 90, are
synthetic demonstration values. They are not clinical recommendations.

## 5. Validation and unusual values

The incoming-reading API checks selected data constraints, including
identifiers, an aware timestamp, finite numbers and an SpO2 value within
the accepted 0–100 range. Some other numeric fields must be greater than
zero.

These checks are not a complete sensor-fault or clinical-plausibility
assessment. For example, accepting a number does not prove that it is
plausible or clinically safe. An unusual value alone does not prove that
a sensor is faulty.

The prototype should distinguish these concepts in its documentation:

- **Missing:** an expected value is absent or null.
- **Malformed or rejected:** the value does not meet an API format or
  validation constraint.
- **Unusual:** a measurement may be unexpected but could still be meaningful.
- **Suspected sensor fault:** a possible equipment or data problem that
  requires investigation; it is not established by an unusual value alone.

The dashboard has a separate review list for accepted readings. It shows
the event, field, recorded value and reason for each selected unusual
measurement. The API preserves the values and keeps the usual model and
rule-alert behaviour. A Normal prediction leaves the flag visible.
Incomplete events can be flagged for the fields that are present.

The prototype reuses the single-field screening ranges from the earlier
synthetic batch exercise in `simulator/detect_faults.py`. The ranges
include the simulator's generated examples, including deliberately severe
examples. This leaves room to demonstrate genuine model alerts while
calling attention to values outside the reference range. Both endpoints
are included. The ranges are review criteria for this demonstration and
have no clinical validation or authority as sensor limits.

| Field | Unit in this project | Inclusive demonstration review range |
|---|---|---|
| Heart rate | beats per minute | 20 to 250 |
| SpO2 | percent | 50 to 100 |
| Systolic blood pressure | mmHg | 40 to 300 |
| Diastolic blood pressure | mmHg | 20 to 200 |
| Temperature | degrees Celsius | 25 to 45 |

The input contract is documented in the [data card](../data/DATA_CARD.md).
The review checks cover single measurements. Glucose, unit conversion,
relationships between measurements and change over time remain outside
these checks.

A reading rejected by the API, such as SpO2 above 100%, follows the existing
feed review path and does not reach the model. A value can still be accepted
by the API and flagged for review, as with SpO2 below 50%. The accepted and
rejected lists load independently. A feed queue problem does not hide the
accepted items.

## 6. Retries and event identity

Each accepted event has an event ID. For selected incomplete-event retries:

- An identical retry is recognised as already stored and does not create
  a second event or alert.
- An omitted optional vital field and that same field explicitly set to
  `null` are treated as equivalent when comparing retries.
- A changed measurement with the same event ID is treated as a conflict;
  the existing stored event is not overwritten.
- An event ID already used by a complete reading cannot also be used for
  an incomplete event.

The first validated payload remains stored. Equivalence for retry
comparison does not rewrite that stored payload.

Selected API tests cover omitted-to-null and null-to-omitted retries,
a changed SpO2 conflict, and the resulting event and alert counts.
These tests do not prove that every possible retry or conflict is handled.

## 7. Feed review and incomplete events

The feed maintains a local queue for readings awaiting confirmation.
Selected HTTP 422 responses can move an event to a separate local review
list. The dashboard can show selected feed review items for assigned
patients as data-quality issues.

A direct API request rejected with HTTP 422 does not necessarily enter
the feed review list. A review item does not by itself mean that a
reading was assessed for deterioration. Requeueing an item does not
correct it.

The earlier disappearance of one live review item remains unexplained.
A later controlled item persisted and was explicitly removed; that later
check did not establish why the earlier item disappeared.

An incomplete event accepted by the API is stored separately from feed
review items. The current feed normally generates complete readings; it
does not automatically generate incomplete readings for its regular run.

On 18 November 2026, one incomplete synthetic event was manually placed
in an isolated copy of the feed queue and sent to a local API. It appeared
in the dashboard as an incomplete event with an open rule-based SpO2 alert.
An identical queued retry was confirmed and removed without creating a
second event or alert. This was one controlled demonstration, not proof
of reliable handling for all feed or network failures.

## 8. Delayed readings, silent sensors and unresolved work

The live simulator waits five seconds between rounds. The small local
demonstration uses a fixed 15-second window for delivery and short retries,
independent of the simulator interval. A reading is labelled delayed when
its first receipt is **more than 15 seconds** after measurement. Exactly
15 seconds is within the window. The window measures delivery delay and
carries no clinical meaning.

On 21 November, two-round runs against an isolated local API measured
7.05 to 7.12 seconds between samples for each of the default three
patients. All six readings arrived within 1.70 seconds and none was
flagged as delayed. With all 60 synthetic profiles, per-patient spacing
was 22.36 to 34.05 seconds and first-receipt delay reached 33.76 seconds.
The queue drained, but 108 of 120 readings were flagged. Another reading
placed in the queue with a measurement time 20 seconds earlier was stored
as Normal and flagged as delayed at 20.03 seconds.

The feed sleeps after it has tried the queued sends for the round. As
patient count, send time or retries increase, the same 15-second window
can add review items for normal delivery under load. Keep this window
for the small demonstration. A larger deployment needs measurements of
ordinary delivery and backlog recovery before choosing its review window.

The measurement and first receipt times remain stored. The dashboard
shows both times, elapsed seconds and arrival status. Older records with
unusable timestamps show an unknown arrival status. The existing
five-minute future clock allowance continues to apply.

- **Delayed complete reading:** stored and classified as usual, listed
  for review and marked delayed in history. A Normal prediction by itself
  creates no alert. The existing configurable SpO2 rule can still create
  one if the measured value is below the configured minimum.
- **Delayed Critical or threshold alert:** saved and available for
  acknowledgement. The alert list marks it as delayed at arrival, even
  though its creation time is recent.
- **Delayed incomplete reading:** stored in the incomplete-events list
  and flagged for delay. It skips the full model. If the existing SpO2
  rule creates an alert, it remains available and carries the event's
  delayed label.

The accepted-reading list derives flags from the saved values and original
timestamps. A retry does not add another issue, change the first receipt
time or duplicate the alert. There is no separate review-resolution record.

A silent sensor cannot be identified from an individual event that never
arrives. Detecting an expected but absent event requires a separate
monitoring policy, which is not demonstrated here.

Other outstanding work includes:

- A complete operator workflow for missing, invalid or unknown identifiers.
- Anomaly checks beyond the selected demonstration ranges and monitoring across readings.
- A correction, review, resolution and audit workflow.
- A separate audit trail for who acknowledged an alert and when.
- Additional investigation of the unexplained feed-review discrepancy.
- More evidence for interrupted operation and recovery.

## 9. Evidence and test results

Existing evidence includes:

- `docs/missing_reading_tests_2026-11-17.md`: historical rejected-reading
  checks from the earlier implementation.
- `docs/feed_review_tests_2026-11-17.md`: selected feed-review checks.
- `docs/feed_requeue_tests_2026-11-17.md`: selected requeue checks.
- `docs/feed_review_reason_tests_2026-11-17.md`: selected review-reason checks.
- `docs/data_quality_dashboard_tests_2026-11-17.md`: selected dashboard and
  access checks.
- `docs/incomplete_event_tests_2026-11-18.md`: the earlier direct
  API-to-dashboard incomplete-event check and recorded 135-test run.
- `tests/test_incomplete_reading_api.py`: selected incomplete-event and
  retry tests, including omitted and explicit-null fields.

After the retry comparison and dashboard wording changes on 18 November
2026, a full suite run on an isolated copy reported **137 passed,
1 warning in 69.74 seconds**. A temporary test-folder fixture was used
to work around permissions in the assistant's environment. Python later
reported a temporary-folder cleanup permission error. The warning concerns
Starlette TestClient's deprecated use of `httpx`.

A subsequent [fresh-database rehearsal](demo-rehearsal-2026-11-18.md) checked the protected feed, omitted-to-null retry, invalid SpO2 review, delay display and incomplete-alert acknowledgement together.

On 20 November 2026, the full suite on the final working-tree code based
on `dac72fa` reported **151 passed, 1 warning in 75.25 seconds**. The
Windows runner used accessible workspace temporary folders. The warning
was Starlette TestClient's existing httpx deprecation. A focused run
passed 33 tests, and the isolated local HTTP and Streamlit AppTest
rehearsal passed all ten checks. A 21 November full-suite rerun on the
same R9 Python files reported **151 passed, 1 warning in 149.93 seconds**.
The measured SHA-256 fingerprint across the five Python files matched
the code prepared for commit.

Later on 21 November 2026, the full suite ran from a clean checkout of
`4bd97caaaa31a92cb2c14219fddc0310aa38b7c1` (the fixed 15-second delay
policy) and reported **151 passed, 1 warning in 88.00 seconds**. There
were zero failures and pytest exited with code 0. The Windows runner
redirected pytest temporary folders to a disposable directory under
the ignored `data/private/` path to work around folder permissions.
The directory was removed successfully after the run. The warning was
`StarletteDeprecationWarning` for using `httpx` with `starlette.testclient`.

The new [API regressions](../tests/test_clinician_data_quality.py) use
the saved model and a synthetic patient. Heart rate 400, temperature 900
and systolic pressure 5000 are stored, flagged and retain their Critical
alerts. Heart rate 0.1 and temperature minus 50 are stored and flagged
even though the model predicts Normal. SpO2 150 still returns HTTP 422.
The audit timestamp from November 2020 produces a delay flag whether
the prediction is Normal or Critical. The Critical alert remains open
and can be acknowledged. The tests also cover boundary values, both kinds
of retries, the delayed incomplete rule alert and clinician access.
A [dashboard test](../tests/test_dashboard_data_quality.py) confirms
that accepted flags are visible independently of feed review and that
complete alerts show their arrival status.

### Browser verification on 21 November 2026

Brave displayed the following cases using an isolated database and a
synthetic clinician assigned to P001. One screenshot shows all three
cases together. [View the browser screenshot](results/r9-browser-review-2026-11-21.png).

| Case | Observed dashboard result |
|---|---|
| `R9-UNUSUAL` | Accepted-reading review listed temperature minus 50 and the demonstration range reason. Patient history still showed a Normal model prediction. |
| `R9-DELAYED-CRITICAL` | The complete-reading alert stayed open and displayed Delayed beside an on-time Critical control. |
| `R9-DELAYED-INCOMPLETE` | The stored incomplete event displayed Delayed and identified the missing heart rate. Its open SpO2 rule alert appeared separately from the complete-reading list. |

These results are evidence for the cases tested. They do not establish
that all missing, delayed or anomalous readings are handled without
false or missed alerts.

## 10. Sources and assumptions

The following sources provide context about pulse-oximeter measurement
limitations. They do not validate the demonstration threshold or this
prototype.

Medicines and Healthcare products Regulatory Agency (MHRA) (2021)
*The use and regulation of pulse oximeters (information for healthcare
professionals)*. Available at:
https://www.gov.uk/guidance/the-use-and-regulation-of-pulse-oximeters-information-for-healthcare-professionals
(Accessed: 17 November 2026).

NHS England (2018) *Risk of harm from inappropriate placement of pulse
oximeter probes*. Available at:
https://www.england.nhs.uk/2018/12/risk-of-harm-from-inappropriate-placement-of-pulse-oximeter-probes/
(Accessed: 17 November 2026).

## 11. Requirement status

**R9 remains partially implemented and partially tested.**

The prototype demonstrates selected review and freshness checks for
complete and incomplete synthetic readings and retains delayed alerts.
Silent sensors, wider anomaly checks and review resolution remain open.
Clinical safety and real-world reliability remain unverified.