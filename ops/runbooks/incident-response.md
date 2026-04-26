# Data Incident Response Runbook

## Trigger conditions
- Quality check failure in GE/Soda (`status=failed` in `quality_runs`)
- New severe PII finding in protected columns
- DSAR request approaching SLA breach

## Immediate steps (T+0 to T+15)
1. Confirm failing checks in `GET /api/v1/quality/runs` and `GET /api/v1/quality/violations`.
2. Validate PII findings in `GET /api/v1/pii/findings`.
3. Open DSAR queue in `GET /api/v1/gdpr/dsar`.
4. Register incident record in audit stream (`audit_events`).

## Containment (T+15 to T+45)
1. Pause downstream dbt publish job if data trust score drops below threshold.
2. Isolate offending dataset version in `raw_orders` (retain forensic snapshot).
3. Execute targeted DSAR export/delete simulation where required.

## Recovery (T+45+)
1. Re-run `platform` flow to produce fresh quality/compliance evidence.
2. Verify catalog trust status for curated assets.
3. Attach `reports/benchmark_latest.md` and quality artifacts to incident closure.

## Closure criteria
- Latest GE/Soda runs are successful.
- GDPR controls show compliant or accepted partial with action owner.
- Audit evidence contains full timeline and responsible actor.
