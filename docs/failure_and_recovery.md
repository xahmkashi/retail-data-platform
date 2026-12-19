# Failure and recovery

All of these were run for real against the local test setup; logs are in `logs/pipeline.log`
and every run is recorded in the warehouse table `etl.pipeline_run_log`.

## 1. Wrong password (connection failure)
```
## 1. Wrong warehouse password (connection failure)
Real lines from `logs/pipeline.log`:


## 2. One table fails mid-run (simulated by renaming a staging column)
To test this I renamed `staging.payments.amount` to `amt` and ran `python src/main.py`. Real lines from `logs/pipeline.log`:
```
2026-12-19 16:53:11,177 | INFO  | [payments] start INCREMENTAL since 2026-11-23T04:27:23.138557+00:00
2026-12-19 16:53:12,525 | ERROR | [payments] FAILED: column "amount" of relation "payments" does not exist
2026-12-19 16:53:12,800 | INFO  | ===== run 9104d39c finished in 32.8s, 1 table(s) failed =====
```
The other six tables loaded normally (categories 8, products 48, customers 1, addresses 1, orders 10, order_items 15 rows). `etl.pipeline_run_log` recorded `success` for them and `failed` for `payments`.
Each table loads in its own transaction, so the failed table wrote nothing, and its watermark stayed at `2026-11-23T04:27:23` in both runs.

**Recovery:** I renamed the column back to `amount` and re-ran. The next run started from the same watermark and loaded the missed rows:
```
2026-12-19 16:54:10,681 | INFO  | [payments] start INCREMENTAL since 2026-11-23T04:27:23.138557+00:00
2026-12-19 16:54:12,919 | INFO  | [payments] done: read=10 loaded=10
2026-12-19 16:54:12,949 | INFO  | ===== run 0f2482ab finished in 27.3s, 0 table(s) failed =====
```
No rows were lost and none were duplicated. Connection failures are retried, but a data or schema error like this one is not, because retrying cannot fix it.