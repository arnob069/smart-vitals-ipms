# Feed outage and recovery test — 10 November 2026

## Scope

The test used synthetic patients and readings. The feed stores each reading
in a local SQLite queue before attempting to send it to the API.

## Manual outage and recovery

1. Stopped FastAPI.
2. Ran `python -m simulator.live_feed`.
3. The feed generated six readings over two rounds. Connection attempts
   failed, and the feed reported **6 readings still queued**.
4. Restarted FastAPI.
5. Ran `python -m simulator.live_feed --retry-only`.
6. All six retries returned HTTP 201, and the feed reported **0 readings
   still queued**.
7. Queried the main database independently using the six original event
   IDs. Each ID had exactly one matching reading.

## Automated queue tests

Command:

```text
python -m pytest tests/test_live_feed_queue.py -v
```

Result: **4 passed in 0.31 seconds**.

The tests used a temporary queue. They checked that:

- A connection failure leaves a reading queued.
- A confirmed HTTP 201 removes a reading from the queue.
- An HTTP 409 conflict leaves a reading queued for review.
- A queued event remains present after reopening the queue database.

## Limitations

This was a short, controlled outage test. It does not establish continuous
operation, long-term reliability or completion of R2 or R9.

The feed retains non-201 responses, including 409 conflicts, for review. It
does not yet reconcile whether a conflicting stored event has the same
content, provide retry limits, or implement a delayed-reading policy. A lost
response after the server stored a reading was not tested end to end.

The local queue and API are prototype components for synthetic data; the
system has not been clinically validated.

## AI assistance

Codex suggested the queue implementation and tests, guided the outage and
recovery checks, and drafted this record from my reported results. I entered
the code, ran the commands and checked the displayed output.