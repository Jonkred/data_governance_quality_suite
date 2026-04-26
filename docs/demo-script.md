# Demo Script (10-15 minutes)

1. Start services:
```bash
docker compose up -d postgres api ui
docker compose --profile pipeline run --rm platform
```

2. Open UI `http://localhost:5173` and authenticate with Basic Auth credentials.

3. Show quality trend panel:
- Explain GE schema/business rules + Soda freshness/volume signals.
- Open API docs (`/docs`) and inspect `/quality/runs`.

4. Show PII findings:
- Highlight detected entities and coverage.
- Discuss fallback behavior (regex) and production option (Presidio NLP models).

5. Show GDPR workflow:
- Create DSAR export/delete requests from UI.
- Demonstrate state transitions and audit trail (`/gdpr/audit`).

6. Show catalog trust exposure:
- Open `/catalog/assets`.
- (Optional) Start Amundsen stack and run metadata ingestion.

7. Show benchmark evidence:
- Open `reports/benchmark_latest.md`.
- Explain reproducible baseline vs governed response time reduction.
