# Timed synthetic feed test — 10 November 2026

## Method

Started the local FastAPI application and ran:

```text
python -m simulator.live_feed
```

The feed used the existing synthetic patient profiles and vital-sign
generator. It sent readings for P001, P002 and P003 in two rounds, with a
five-second pause between rounds.

## Results

The feed reported **6 successful requests and 0 failed requests**. All six
returned HTTP 201.

An independent SQLite query using the six event IDs found **6 matching
readings**:

- Five were classified Normal and had no linked alert.
- One was classified Critical: event
  `LIVE-94fe760d-9df0-45ff-8a13-7581bacf8491` for P002.
- That Critical event had an open alert assigned to CL001.

The readings and patient profiles were synthetic. This was an integration
check, not a clinical validation or a measure of model generalisation.

## Limitations

This was a short, finite test while the API was available. The feed does
not yet queue or retry failed readings, and outage recovery was not tested.
It does not establish continuous operation or completion of R2 or R9.

The alert was verified in SQLite; this test did not independently verify
notification delivery or the dashboard.

## AI assistance

Codex reviewed the existing generator, suggested the timed feed and database
query, and drafted this record from the reported results. I entered the code,
ran the feed and query, and checked the displayed output.