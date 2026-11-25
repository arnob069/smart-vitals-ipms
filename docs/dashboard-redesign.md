# Dashboard redesign

## Baseline and review

The existing dashboard is recoverable from `dashboard-baseline-7822ded`
and `master`. The redesign is being reviewed on
`feature/dashboard-redesign`. The [earlier browser evidence](missing-data-policy.md#browser-verification-on-21-november-2026)
documents the earlier layout and test cases.

## Visual foundation

The reference uses a navy workspace sidebar, teal banner, summary cards
and a patient roster next to a trend chart. The redesign keeps those
visual priorities and uses native Streamlit controls for sign-in,
navigation and clinician actions. The pulse artwork is decorative and
the educational prototype and simulated-data labels remain visible.

- The cards count assigned patients, open complete alerts, open incomplete
  SpO₂ rule alerts, accepted reading flags and feed review items. Counts
  come from responses for the signed-in clinician. An unavailable source
  is labelled separately from a successful response with zero items.
- The roster displays the recorded risk group. The group describes the
  synthetic profile. It is separate from a model prediction or alert.
- The Overview chart fetches one chosen assigned patient's stored SpO₂
  measurements and displays UTC timestamps. Scatter points keep gaps
  between readings visible.
- The mockup's sensor-online state, per-patient real-time vitals table,
  system-health panel and Reports destination are outside this redesign.
  The current API has no sensor connectivity, combined latest-readings
  endpoint, comprehensive health model or reporting workflow.
- Patient details, complete-reading alerts and data quality have working
  destinations with the existing controls. Their detailed visual
  treatment is scheduled for Stage 3 after approval.

The simulator, trained model, ingestion protection, database schema and
15-second arrival policy are outside the visual scope. Separate incomplete
events, their rule alerts and delayed complete alerts retain their existing
meaning. See the [missing-data policy](missing-data-policy.md).

## Stage 2 verification

On 25 November 2026, the four focused Streamlit dashboard tests passed
in 12.71 seconds. The integrated rehearsal passed all ten checks against
a local API with fresh synthetic databases. Both used accessible
temporary folders to work around Windows permissions. The preview
screenshots are for design approval. The full suite and final assessment
evidence are scheduled for Stage 4.

The Chrome preview used an isolated API and synthetic records. It verified
rejected and successful sign-in, sign-out, all four navigation destinations,
the Overview counts and roster against authorised responses, and the
stored SpO₂ plot. The laptop layout was captured at 1536 × 960 and the
narrow layout at 420 × 900.

## Stage 3 design decisions

- Sign-in uses a centred layout with one educational-prototype notice.
  The sidebar keeps the native keyboard-operable radio group and the
  active highlight while hiding its decorative radio circles.
- The authorised patient-list endpoint returns profiles. The history
  endpoint returns readings for one assigned patient. The Overview
  reuses the selected trend patient's history to show the most recently
  measured complete reading, its heart rate, SpO₂ and model severity.
  The full roster keeps profile information because adding a separate
  history request per row would increase traffic and load.
- Patient details uses the same chart style for all six vital signs,
  with units and UTC tooltips. Scatter points represent stored
  measurements. The threshold panel displays the saved value returned
  by the existing update endpoint.
- The Alert centre shows complete-reading alerts and incomplete-event
  SpO₂ rule alerts in separate panels. Acknowledgement keeps the original
  API routes. Model severity, profile risk, arrival status and missing
  data have separate labels.
- Data quality keeps the feed's submitted timestamp and rejection
  reason, accepted-reading flags and stored incomplete events visible
  in three sections. A failed request has a different state from an
  empty response. Existing review limits, including the 60-patient
  timing limitation, remain documented in the missing-data policy.

## Stage 3 verification

On 25 November 2026, the focused dashboard, clinician data quality,
incomplete-event, acknowledgement, threshold and patient-history suites
reported **39 passed, 1 warning in 74.17 seconds**. The warning was the
existing Starlette TestClient `httpx` deprecation. The integrated
rehearsal passed all ten checks. Both runs used disposable Windows
temporary folders and cleaned up successfully.

Chrome verified both synthetic clinician accounts and assignment
restrictions, keyboard navigation, the single sign-in notice, and all six
vital charts. The browser checks confirmed unavailable glucose for a
patient without stored glucose, and a P005 threshold save that left the
P001 threshold unchanged. Both alert acknowledgement actions were
confirmed through the API. The isolated scenario showed a rejected SpO₂
submission, an accepted unusual temperature, delayed and on-time
Critical alerts, and a missing heart rate on a separate incomplete
event. The 420-pixel Overview had no horizontal page overflow. Wide
record tables still scroll independently.

## Stage 4 closeout

Patient details displays compact cards for the latest stored complete
reading, with units for heart rate, SpO₂, blood pressure, temperature and
glucose where applicable. Smaller grids show readable UTC dates,
human-readable status labels and coloured model-severity cells while
retaining raw values. The feed's submitted timestamp stays as supplied
so invalid input can be inspected. Large grids retain their raw display
to avoid sending a second full formatted copy.

See the [final verification record](dashboard-verification-2026-11-25.md)
for the exact test snapshot, P005 demonstration and dated before-and-after
browser evidence. The previous assessment evidence remains in place.
