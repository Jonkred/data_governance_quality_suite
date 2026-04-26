param(
  [switch]$WithCatalog
)

docker compose up -d postgres api ui

if ($WithCatalog) {
  docker compose -f catalog/docker-compose.amundsen.yml up -d
}

Write-Host "Base stack is up."
Write-Host "Run pipeline manually with:"
Write-Host "  docker compose --profile pipeline run --rm platform"
