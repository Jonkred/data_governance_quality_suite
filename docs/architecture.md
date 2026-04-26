# Architecture

```mermaid
flowchart LR
    A[Public E-commerce Dataset] --> B[Prefect Pipeline]
    B --> C[(PostgreSQL)]
    B --> D[Great Expectations]
    B --> E[Soda]
    B --> F[PII Scanner<br/>Presidio + Regex]
    B --> G[GDPR Workflows]
    B --> H[Benchmark Evidence]
    B --> I[Catalog Sync]
    C --> J[dbt Models<br/>stg + marts]
    J --> I
    C --> K[FastAPI]
    K --> L[React Dashboard]
    I --> M[Amundsen]
    K --> N[Audit & DSAR APIs]
```

## Key design choices
- Postgres as canonical demo warehouse to keep local/AKS behavior aligned.
- Dual quality stack (GE + Soda) to show complementary rule coverage.
- Compliance modeled as executable workflows, not only static scorecards.
- Benchmark evidence generated automatically for portfolio claims.
