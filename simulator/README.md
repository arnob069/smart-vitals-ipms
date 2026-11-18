# Synthetic feed and data generation

From the repository root, `python -m simulator.live_feed` sends a finite set of rounds for a subset of profiles in `data/synthetic_patients.csv` to the local API. The feed stores pending readings and selected rejected events in a local SQLite queue and review list.

- Retry pending readings with `python -m simulator.live_feed --retry-only`.
- List review items with `python -m simulator.live_feed --review-only`.
- Move one item back to pending with `python -m simulator.live_feed --requeue EVENT_ID`. Run retry separately to send it.

The [data card](../data/DATA_CARD.md) describes the offline generation and fault scripts. The [missing-data policy](../docs/missing-data-policy.md) describes live handling and its limits.
