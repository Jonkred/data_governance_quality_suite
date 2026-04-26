# Data Governance & Quality Suite

End-to-end data governance platform with automated quality checks, PII detection, GDPR workflows, self-service catalog integration, and reproducible benchmark evidence.

This repository is designed as a portfolio-grade, production-style monorepo that demonstrates practical data governance execution, not only documentation.

## Outcome Highlights
- Automated quality controls with **Great Expectations + Soda**.
- PII inventory with **Presidio + deterministic regex fallback**.
- GDPR core workflows: inventory, DSAR lifecycle (export/delete simulation), retention policies, immutable audit trail.
- Self-service API + dashboard with compliance posture and operational telemetry.
- Metadata and lineage exposure to **Amundsen**.
- Reproducible benchmark report supporting response-time reduction claims.
- Local execution and AKS deployment path.

## Technology Stack
- Python (FastAPI, Prefect, SQLAlchemy, pandas)
- dbt (Postgres)
- Great Expectations
- Soda
- Presidio
- React + Vite
- Amundsen
- Docker / Docker Compose
- Terraform + Kubernetes (AKS)
- GitHub Actions

## Monorepo Layout
```text
.
|-- api/                     # FastAPI backend + typed contracts + tests
|-- platform/                # Prefect governance pipeline + quality/compliance logic + tests
|-- ui/                      # React dashboard
|-- dbt/                     # Data models (staging + marts) and tests
|-- catalog/                 # Amundsen stack and metadata ingestion helpers
|-- infra/
|   |-- terraform/           # Azure infrastructure (AKS/ACR/RG/Log Analytics)
|   `-- k8s/                 # Kubernetes manifests (api/ui/cronjob/ingress)
|-- ops/runbooks/            # Operational procedures
|-- docs/                    # Architecture, demo script, troubleshooting
|-- scripts/                 # Local run and smoke test scripts
`-- setup.ps1                # One-command full environment bootstrap
```

## One-Command Setup (Recommended)
Builds images, starts services, runs the pipeline, and executes smoke tests with PASS/FAIL output:

```powershell
powershell -ExecutionPolicy Bypass -File .\setup.ps1
```

Useful options:

```powershell
# Skip catalog startup
powershell -ExecutionPolicy Bypass -File .\setup.ps1 -WithoutCatalog

# Skip image rebuild
powershell -ExecutionPolicy Bypass -File .\setup.ps1 -SkipBuild
```

## Architecture
- Full architecture diagram: [`docs/architecture.md`](docs/architecture.md)
- Data path:
  1. Public e-commerce dataset ingestion to `raw_orders`.
  2. dbt transforms to curated analytical models (`stg_orders`, `dim_customers`, `fct_orders`).
  3. Quality checks (GE + Soda) write evidence to `quality_runs` and `quality_violations`.
  4. PII scan writes `pii_findings`.
  5. GDPR workflows update `compliance_controls`, `dsar_requests`, `audit_events`.
  6. Catalog sync updates `catalog_assets` and Amundsen seed payload.
  7. Benchmark writes reproducible KPI evidence to `reports/benchmark_latest.*`.

## Core API Endpoints
Base URL: `http://localhost:8000/api/v1`

- `GET /quality/runs`
- `GET /quality/rules`
- `GET /pii/findings`
- `GET /compliance/posture`
- `GET /compliance/overview`
- `GET /gdpr/dsar`
- `POST /gdpr/dsar`
- `POST /gdpr/dsar/{id}/export`
- `POST /gdpr/dsar/{id}/delete`
- `GET /catalog/assets`

Auth model: HTTP Basic Auth (v1).

## Quickstart (Manual Local Path, <15 minutes)

### Prerequisites
- Docker + Docker Compose
- Python 3.11+ (for local scripts/tests)
- Node 22+ (only if running UI outside Docker)

### 1) Configure env
```bash
cp .env.example .env
```

### 2) Start base stack
```bash
docker compose up -d postgres api ui
```

### 3) Run governance pipeline
```bash
docker compose --profile pipeline run --rm platform
```

### 4) Access
- API docs: `http://localhost:8000/docs`
- UI: `http://localhost:5173`
- Default auth: `admin / change-me`

### 5) Validate smoke tests
```bash
python scripts/smoke_test.py
```

### 6) Watch runtime test flow
```bash
docker compose logs -f api
```

## Airflow + Airbyte + dbt Integration (Governance-Only)

If ingestion and transformations are already orchestrated in your environment,
run only the governance controls from this suite after `dbt test`.

### Local governance-only command
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\run_governance_only.ps1 -SkipBenchmark
```

### Python entrypoint (inside `platform/`)
```bash
python run_governance_only.py --skip-benchmark
```

### Example Airflow DAG
- Path: `ops/airflow/dags/dgqs_airbyte_dbt_governance_dag.py`
- Pipeline shape:
  1. Airbyte sync
  2. dbt build
  3. dbt test
  4. DGQS governance-only checks

## Optional: Full Catalog (Amundsen)
```bash
docker compose -f catalog/docker-compose.amundsen.yml up -d
python catalog/ingestion/ingest_metadata.py
```
Amundsen UI: `http://localhost:5000`

## Running Without Docker (Service by Service)

### API
```bash
cd api
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### Platform pipeline
```bash
cd platform
pip install -r requirements.txt
python run_pipeline.py
```

### UI
```bash
cd ui
npm install
npm run dev
```

## Testing

### API tests
```bash
cd api
pytest -q
```

### Platform tests
```bash
cd platform
pytest -q
```

## AKS Deployment (Low-Cost Demo Profile)

### 1) Provision infrastructure
```bash
cd infra/terraform
cp terraform.tfvars.example terraform.tfvars
terraform init
terraform plan
terraform apply
```

### 2) Build and publish images
- Push `api`, `platform`, `ui` images to ACR or GHCR.

### 3) Update manifests
- Replace image references in `infra/k8s/base/*.yaml`.
- Update secret values in `infra/k8s/base/secret.yaml`.

### 4) Deploy to AKS
```bash
kubectl apply -k infra/k8s/base
```

## CI/CD
- CI pipeline: `.github/workflows/ci.yml`
  - API tests
  - Platform tests
  - UI build
- CD pipeline: `.github/workflows/cd-aks.yml`
  - Build/push images
  - Terraform plan/apply gate
  - AKS deployment + smoke check

## Benchmark Evidence
- Generator: `platform/governance_suite/evidence/benchmark.py`
- Output:
  - `reports/benchmark_latest.json`
  - `reports/benchmark_latest.md`

The benchmark is deterministic by seed and compares baseline incident response time versus governed process time.

## Runbooks and Operations
- Local operations: `ops/runbooks/local-operations.md`
- Incident response: `ops/runbooks/incident-response.md`
- Demo walkthrough: `docs/demo-script.md`
- Troubleshooting: `docs/troubleshooting.md`

## Security and Compliance Notes
- v1 uses Basic Auth and Kubernetes secrets for portability.
- v2 recommendation: Azure Entra ID (OIDC), managed identity, Key Vault CSI Driver, and signed image enforcement.
- DSAR and delete workflows are simulation-first for safe demo execution.

## License
MIT
