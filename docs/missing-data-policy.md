# Missing-data policy for Smart Vitals

**Status:** Partially implemented and tested

**Last updated:** 18 November 2026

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

The existing batch fault-detection scripts are not evidence that the live
API handles every anomalous reading safely. Broader anomaly handling
remains unfinished.

When the feed receives a selected validation error, such as an SpO2 value
outside the API's 0 to 100 range, the review list names the invalid field
without including the value in the reason. The event stays in review and
does not reach the model. Values within the accepted range may still be
unusual. Review is a signal for investigation and does not assess patient
deterioration.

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

The dashboard shows receipt time minus measurement time in seconds for accepted complete and incomplete events. Delay is visible alongside the original timestamp and does not change model or rule-alert decisions. The API still rejects timestamps more than five minutes in the future. A complete policy for delayed readings,
including how old events affect alerts, remains unfinished.

A silent sensor cannot be identified from an individual event that never
arrives. Detecting an expected but absent event requires a separate
monitoring policy, which is not demonstrated here.

Other outstanding work includes:

- A complete operator workflow for missing, invalid or unknown identifiers.
- Broader handling of anomalous but potentially meaningful values.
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

The work above improves visibility of selected incomplete readings and
demonstrates a separate SpO2 rule, but it does not establish complete,
reliable or clinically safe handling of missing, delayed or anomalous
readings.