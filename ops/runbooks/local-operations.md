# Local Operations Runbook

## Start stack
```bash
docker compose up -d postgres api ui
docker compose --profile pipeline run --rm platform
```

## Optional catalog stack
```bash
docker compose -f catalog/docker-compose.amundsen.yml up -d
python catalog/ingestion/ingest_metadata.py
```

## Access points
- API: `http://localhost:8000/docs`
- UI: `http://localhost:5173`
- Amundsen: `http://localhost:5000`

## Authentication
- Basic Auth username: `admin`
- Basic Auth password: `change-me`

## Smoke test
```bash
python scripts/smoke_test.py
```

## Shutdown
```bash
docker compose down
docker compose -f catalog/docker-compose.amundsen.yml down
```
