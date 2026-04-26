# Troubleshooting

## API returns 401
- Ensure the UI login uses the same credentials from `.env`.
- Verify `DGQS_BASIC_AUTH_USERNAME` and `DGQS_BASIC_AUTH_PASSWORD`.

## Pipeline cannot connect to Postgres
- Confirm Postgres health in Docker Compose.
- Validate `DGQS_DATABASE_URL` format.

## dbt step skipped
- `dbt` CLI is not available inside the runtime environment.
- Install dbt dependencies or run via `platform` container.

## Amundsen not showing assets
- Ensure all Amundsen containers are healthy.
- Run ingestion script: `python catalog/ingestion/ingest_metadata.py`.

## Virtual environment broken on Windows
- Symptom examples:
  - `.venv\Scripts\Activate.ps1` does not exist.
  - `python -m pip` fails with `No module named 'pip._vendor...'`.
- Recreate the venv from scratch:
  - `Remove-Item -Recurse -Force .venv`
  - `py -3.10 -m venv .venv`
  - `.\.venv\Scripts\Activate.ps1`
  - `python -m pip install --upgrade pip`

## Soda checks fall back automatically
- If Soda cannot initialize due environment constraints, fallback checks run.
- Review run details in `quality_runs.details`.
