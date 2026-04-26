install-api:
	pip install -r api/requirements.txt

install-platform:
	pip install -r platform/requirements.txt

install-ui:
	cd ui && npm install

test-api:
	cd api && pytest -q

test-platform:
	cd platform && pytest -q

ui-build:
	cd ui && npm run build

up:
	docker compose up -d postgres api ui

pipeline:
	docker compose --profile pipeline run --rm platform

catalog-up:
	docker compose -f catalog/docker-compose.amundsen.yml up -d

smoke:
	python scripts/smoke_test.py
