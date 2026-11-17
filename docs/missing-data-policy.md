# Missing-data policy for Smart Vitals

**Status:** Proposed design for an educational prototype  
**Date:** 17 November 2026  
**Data:** Synthetic only

## 1. Purpose

This document records the proposed approach for handling incomplete synthetic vital-sign readings in Smart Vitals.

The aim is to make missing information visible while considering whether other values in the same event can be checked separately.

This policy is a design proposal. It does not mean that the proposed behaviour has been implemented or tested.

Smart Vitals is not clinically validated and must not be used for real patient monitoring or clinical decisions.

## 2. Current behaviour and known gap

The `/readings` API currently requires heart rate, SpO2, systolic blood pressure, diastolic blood pressure and temperature. Glucose is required for a patient whose stored profile has the diabetes flag.

In a local synthetic test on 17 November 2026, a reading for P001 had no heart-rate field and had an SpO2 value of 85. The API returned HTTP 422. No reading or linked alert was stored for that event.

The SpO2 value was chosen for testing and is not clinical guidance.

This demonstrates a gap: rejecting the whole event means the available SpO2 value was not assessed for an alert.

Evidence: `docs/missing_reading_tests_2026-11-17.md`.

## 3. Current review workflow

When the timed feed receives HTTP 422 for a queued event, it can move the event and its original payload to a local review list.

The protected clinician endpoint and dashboard can show selected review items for currently assigned patients. These appear as data-quality issues, separate from model alerts.

This workflow has limitations:

- A direct API request rejected with HTTP 422 does not necessarily enter the feed review list.
- A review item does not mean the incomplete reading was assessed for deterioration.
- Events without a usable assigned patient need an operator workflow.
- Requeueing does not correct the event.
- A complete correction, resolution and audit workflow is unfinished.
- An earlier live review item disappeared for an unknown reason. A later controlled recheck persisted across commands, but did not explain the earlier disappearance.

Evidence:

- `docs/feed_review_tests_2026-11-17.md`
- `docs/feed_requeue_tests_2026-11-17.md`
- `docs/feed_review_reason_tests_2026-11-17.md`
- `docs/data_quality_dashboard_tests_2026-11-17.md`

## 4. Proposed policy for incomplete events

### 4.1 Preserve and identify the event

Where the system can accept an event for review, it should preserve the original payload and identify which required values are missing.

The event should be clearly labelled **incomplete**. Missing values should not be silently replaced with invented measurements.

The design must specify what happens when the event ID, patient ID or timestamp is missing or invalid. These cases cannot automatically be treated in the same way as a valid, identified patient event.

### 4.2 Full-model classification

An incomplete event should not receive a full-model classification under this policy.

The existing model pipeline can impute some missing values, including glucose for non-diabetic patients, but one reported example is not enough to establish that imputation of missing sensor measurements is reliable.

Any future use of imputation for missing required sensor values would need a separate justification and evaluation.

### 4.3 Separate checks on available values

A value that is present may be checked separately if it passes the relevant format and validity checks.

For the first investigation, consider using a patient's configured SpO2 minimum as an explicitly labelled **synthetic demonstration rule**:

- If the present SpO2 value meets the documented rule, a separate rule-based alert could be created.
- The missing-data issue would still be shown.
- The rule-based alert must not be presented as a model prediction.
- The event must not be described as fully assessed.

The exact comparison, behaviour when no threshold is configured, storage design and handling of invalid values must be decided and tested before implementation.

Existing thresholds and test values in the prototype are not validated clinical thresholds. No clinical threshold is established by this document.

### 4.4 Non-diabetic glucose

Under the current prototype assumption, glucose is not applicable for a patient whose stored profile does not have the diabetes flag. A null glucose value in this case must not automatically be treated as a sensor fault.

This is a project assumption, not a general statement about clinical practice.

## 5. Anomalous and faulty values

A value can be unusual without proving that a sensor is faulty. The system should distinguish:

- A missing value.
- A malformed value or a value outside the accepted data format.
- An unusual but potentially meaningful measurement.
- A suspected sensor fault requiring review.

The existing batch fault-detection scripts contain educational rules, but these are not evidence that the live API safely handles every anomalous value.

Validity ranges, units, assumptions and the treatment of uncertain values need to be justified and tested before they are used in the proposed workflow.

## 6. Duplicates, delayed events and silent sensors

These cases require separate policies and tests:

- **Identical duplicate:** check that a retry does not create another reading or alert.
- **Conflicting duplicate:** preserve the evidence and identify the conflict rather than silently overwriting the original event.
- **Delayed event:** record measurement and receipt times and define how an older event affects history and alerts.
- **Silent sensor:** define when a missing expected event becomes a data-quality issue. A missing event cannot be detected from an individual incomplete request alone.

Selected retry and duplicate cases have already been tested, but these results do not prove that all cases are handled correctly.

## 7. Proposed first test cases

These are planned tests, not passed tests.

| Case | Proposed outcome to investigate |
|---|---|
| Missing heart rate; valid SpO2 crosses an explicitly configured synthetic threshold | Record an incomplete-data issue and a separate rule-based alert; do not create a full-model prediction. |
| Missing heart rate; valid SpO2 does not cross the configured threshold | Record an incomplete-data issue; do not create a threshold alert or full-model prediction. |
| Missing heart rate; no SpO2 threshold configured | Record an incomplete-data issue; explicitly show that no threshold assessment was available. |
| Missing heart rate and missing SpO2 | Record the missing fields; do not pretend SpO2 was assessed. |
| Missing required glucose for a diabetic synthetic patient | Record a data-quality issue; consider other available values under the same policy. |
| Null glucose for a non-diabetic synthetic patient | Treat it as not applicable under the current project assumption. |
| Present but malformed or invalid SpO2 | Flag the value for review; do not treat it as a valid threshold measurement. |
| Identical retry of an incomplete event | Define and test that it does not create duplicate issues or alerts. |
| Conflicting event with the same ID | Identify the conflict and preserve the existing record. |
| Delayed incomplete event | Preserve measurement and receipt times; apply the agreed delayed-event policy. |
| Missing or unknown patient ID | Preserve or report the issue through an operator workflow without exposing it to an unrelated clinician. |

The storage design, response codes, alert wording and expected outcomes must be agreed before these cases are implemented as automated tests.

## 8. Sources and assumptions

The following sources provide context about the limitations and risks of pulse-oximeter measurements. They do not validate a threshold or this prototype's proposed design.

Medicines and Healthcare products Regulatory Agency (MHRA) (2021) *The use and regulation of pulse oximeters (information for healthcare professionals)*. Available at: https://www.gov.uk/guidance/the-use-and-regulation-of-pulse-oximeters-information-for-healthcare-professionals (Accessed: 17 November 2026).

NHS England (2018) *Risk of harm from inappropriate placement of pulse oximeter probes*. Available at: https://www.england.nhs.uk/2018/12/risk-of-harm-from-inappropriate-placement-of-pulse-oximeter-probes/ (Accessed: 17 November 2026).

The proposed separate rule-based check is a project design choice. Its rules and assumptions must be documented and evaluated against synthetic examples before implementation.

## 9. Open decisions

Before implementation, decide and document:

1. How incomplete events are received and stored, including direct API requests.
2. How to preserve event identity and prevent duplicate issues or alerts.
3. How a valid patient and current clinician assignment are established.
4. How invalid, missing or unknown identifiers are routed to an operator.
5. What happens when the patient has no configured SpO2 threshold.
6. How incomplete-event alerts are displayed and distinguished from model alerts.
7. How review, correction and resolution are recorded.
8. How old events and failed storage are handled.
9. Whether existing database structures can represent these cases without losing information.

## 10. Requirement status

R9 remains **partially implemented and partially tested**. This policy is a proposal and does not demonstrate that incomplete, delayed or anomalous readings are handled without missed or false alerts.

## 11. AI assistance

Codex inspected the project files, suggested the missing-data policy and drafted this document.

I reviewed and saved the document. The proposed policy has not yet been implemented or tested.