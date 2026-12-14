# Failure and recovery

All of these were run for real against the local test setup; logs are in `logs/pipeline.log`
and every run is recorded in the warehouse table `etl.pipeline_run_log`.

## 1. Wrong password (connection failure)
```
WARNING | check_connection failed (attempt 1/3): ... password authentication failed for user "etl"
WARNING | check_connection failed (attempt 2/3): ...
WARNING | check_connection failed (attempt 3/3): ...
ERROR   | Run aborted: ... password authentication failed
```
The pipeline retries 3 times (waits 5s, then 10s) and then stops with exit code 1. Nothing was written.
(Retrying a wrong password cannot succeed - it is shown here because the same retry logic protects against
real dropped connections, which do recover.)
**Recovery:** fix the value in `.env`, run `python src/main.py` again.

## 2. One table fails mid-run (simulated by renaming a staging column)
```
INFO  | [payments] start INCREMENTAL since 2026-12-14 16:00:36
ERROR | [payments] FAILED: column "amount" of relation "payments" does not exist
INFO  | ===== run 32234bab finished ..., 1 table(s) failed =====
```
`etl.pipeline_run_log` showed `success` for the six other tables and `failed` for `payments`.
Each table loads in its own transaction, so the failed table wrote **nothing** and its watermark did **not** move.
**Recovery:** fix the cause, re-run. The next run picked up from the old watermark:
`[payments] done: read=20 loaded=20` - no rows lost, no duplicates.

## Why re-running is safe
- Loads are `INSERT ... ON CONFLICT (pk) DO UPDATE` (idempotent).
- The watermark is the max `updated_at` actually loaded, saved in the same transaction as the data.
- Boundary rows are re-read (`>=`) and simply overwritten.
