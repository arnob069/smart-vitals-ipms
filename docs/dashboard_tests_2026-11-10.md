# Dashboard checks — 10, 11 and 13 November 2026

## Scope

The local Streamlit dashboard calls the FastAPI clinician endpoints.
The checks below used synthetic patient profiles and readings.

## Manual checks — 10 November 2026

| Check | Observed | Outcome |
|---|---|---|
| Start local dashboard | Sign-in page opened at `127.0.0.1:8501` | Pass |
| Sign in as CL003 | Dashboard showed 20 assigned patients and one open alert | Pass |
| View CL003 alert | The open Critical alert for P001 was visible | Pass |
| View P001 history | Stored readings appeared in the history section | Pass |
| Plot P001 SpO2 | Tooltips showed 87 on 1 November and 96 on 8 November, matching two known stored test readings | Pass |
| Sign out | The clinician sign-in form reappeared | Pass |
| Sign in as CL001 | Dashboard showed 26 patients and two open P002 alerts; the CL003 P001 alert was not visible in the displayed alert table | Pass |

These checks provide partial evidence for R4, R5, R6 and R8. They do not
establish complete application security or clinical validity.

## Chart checks — 11 November 2026

The original line chart was changed to a scatter chart so that it no longer
connects measurements across gaps. The dashboard also displays a caption
explaining that points are stored measurements and times are in UTC.

An initial scatter chart check showed only two points, although the P001
history table contained seven readings. Investigation showed that timestamp
conversion dropped timestamps containing fractional seconds when they were
mixed with timestamps without fractional seconds.

The timestamp conversion was updated to use `format="ISO8601"`. After the
dashboard was rerun, the chart showed additional points at later dates,
with no connecting line.

| Check | Observed | Outcome |
|---|---|---|
| Select P001 and SpO2 | History table showed seven stored readings | Pass |
| Display scatter chart | Separate points appeared without a connecting line | Pass |
| Handle mixed timestamp formats | Additional points appeared after the conversion update | Visual check supports the fix |
| Verify each of the seven points individually | Several readings are close together and points overlap at the displayed scale | Not individually verified on this date |

## Chart data check — 13 November 2026

The dashboard was reopened, and P001's SpO2 chart was selected. The chart's
data-table view showed seven rows. Their values matched the seven SpO2
values in the patient history table: 87, 96, 96, 98, 100, 99 and 96.

The chart data table displayed timestamps to the second. It did not display
the fractional seconds shown for some readings in the patient history table.

| Check | Observed | Outcome |
|---|---|---|
| Compare chart data with P001 history | All seven SpO2 values and timestamps to the displayed second matched the history table | Pass for this test case |
| Inspect overlapping points | The four readings from 10 November appeared close together on the chart | Overlap remains a visual limitation |

This check confirms that the seven values reached the chart data table for
this test case. It does not prove that every point can be distinguished
visually at the displayed scale or establish full chart accuracy.

## Screenshot evidence

- [CL003 dashboard and P001 alert](results/dashboard_cl003_2026-11-10.png)
- [P001 SpO2 chart showing 87](results/dashboard_spo2_87_2026-11-10.png)
- [P001 SpO2 chart showing 96](results/dashboard_spo2_96_2026-11-10.png)
- [CL001 dashboard and P002 alerts](results/dashboard_cl001_2026-11-10.png)
- [Initial P001 scatter chart before timestamp fix](results/dashboard_p001_spo2_scatter_2026-11-11.png)
- [P001 scatter chart after timestamp fix](results/dashboard_p001_spo2_fixed_2026-11-11.png)
- [P001 SpO2 chart data table with seven readings](results/dashboard_p001_spo2_chart_data_2026-11-13.png)

The screenshots show synthetic data and do not contain Authorization headers.

## Limitations

The 10 November line chart connected two readings across a seven-day gap.
That line must not be interpreted as measurements throughout the interval.

The updated scatter chart avoids that connecting line. The 13 November
chart data-table check confirms seven values for the P001 SpO2 test case,
but closely timed readings overlap visually. The data-table display did
not show fractional seconds.

Automatic refresh, full chart accuracy, dashboard error cases, alert
acknowledgement, configurable thresholds and notification delivery remain
untested or unfinished. The application is a local prototype and must use
synthetic data only.

## AI assistance

Codex suggested the dashboard code and checks, prepared copies of the
10 November screenshots, and drafted the original record from my screenshots
and reported results. I entered the code, ran the application, performed the
checks and reviewed the displayed results.

On 11 November, Codex inspected the saved dashboard code and screenshots,
identified the mixed timestamp conversion issue, suggested the updated code,
and drafted the additional record. I entered and saved the code, reran the
dashboard, checked the result and saved the new screenshots.

On 13 November, Codex guided the chart data-table check, compared the
screenshots and drafted this update. I ran the application, selected the
patient and vital sign, opened the chart data table and saved the screenshot.