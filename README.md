# checkout-api — incident sample repo

Sample repository for the RCA Engine Agent demo.

This repo contains logs, source code, and configuration from a real production-style
incident: a **P1 payment outage** caused by a null-pointer regression in `v4.8.1`
activated by a `tax-service` crash.

## Repository structure

```
logs/
  app.log                — checkout-api request log with full error timeline
  tax_service.log        — tax-service crash log (OOM + connection refused)
  deploy.log             — deployment history for the 48h window
  metrics_snapshot.json  — metrics at peak incident time

src/
  payment_orchestrator.py   — contains the null-pointer bug (line 142)
  tax_service_client.py     — HTTP client that returns None on failure

config/
  service.yaml           — service config showing the misconfigured error handler
```

## Incident summary

| Field | Value |
|---|---|
| Incident ID | LIVE-INC-001 |
| Service | checkout-api |
| Severity | P1 |
| Declared | 2026-03-26 10:08 UTC |
| Root cause | Null-pointer in `PaymentOrchestrator.calculate_total()` when `tax-service` returns `None` |
| Trigger | `tax-service` crashed (OOM) at 10:05 UTC after memory pressure following Kafka rebalance |
| Introduced by | PR #2847 in `v4.8.1` — removed null-guard from `calculate_total()` |
| Revenue impact | €28,400 blocked in 3 minutes |
| Resolution | Rolled back to `v4.8.0` at 10:10 UTC |

## How to use with the RCA Engine

1. Push this repo to GitHub (public).
2. Open the RCA Engine UI → **Repo Analyser** tab.
3. Enter your repo URL and click **Fetch & Analyse Repo**.
4. The agent will correlate logs, source code, metrics, and deploy history.
