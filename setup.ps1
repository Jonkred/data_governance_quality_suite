param(
  [switch]$WithoutCatalog,
  [switch]$SkipBuild
)

$ErrorActionPreference = "Stop"

function Write-Step {
  param([string]$Message)
  Write-Host ""
  Write-Host "==> $Message" -ForegroundColor Cyan
}

function Invoke-ExternalCommand {
  param(
    [string]$Executable,
    [string[]]$Arguments,
    [string]$ErrorMessage
  )

  & $Executable @Arguments
  if ($LASTEXITCODE -ne 0) {
    throw "$ErrorMessage (exit code: $LASTEXITCODE)."
  }
}

function Wait-HttpOk {
  param(
    [string]$Url,
    [int]$TimeoutSec = 180
  )

  $deadline = (Get-Date).AddSeconds($TimeoutSec)
  while ((Get-Date) -lt $deadline) {
    try {
      $response = Invoke-WebRequest -Uri $Url -Method Get -TimeoutSec 5 -UseBasicParsing
      if ($response.StatusCode -eq 200) {
        return $true
      }
    } catch {
      Start-Sleep -Seconds 2
    }
  }
  return $false
}

function Invoke-SmokeTest {
  param(
    [string]$BaseUrl,
    [string]$Username,
    [string]$Password
  )

  $token = [Convert]::ToBase64String([Text.Encoding]::ASCII.GetBytes("$Username`:$Password"))
  $headers = @{ Authorization = "Basic $token" }

  $endpoints = @(
    "/quality/runs",
    "/quality/rules",
    "/pii/findings",
    "/compliance/posture",
    "/gdpr/dsar",
    "/catalog/assets"
  )

  foreach ($endpoint in $endpoints) {
    $url = "$BaseUrl$endpoint"
    try {
      $response = Invoke-WebRequest -Uri $url -Method Get -Headers $headers -TimeoutSec 30 -UseBasicParsing
      if ($response.StatusCode -eq 200) {
        Write-Host "[PASS] $endpoint" -ForegroundColor Green
      } else {
        throw "status $($response.StatusCode)"
      }
    } catch {
      Write-Host "[FAIL] $endpoint -> $($_.Exception.Message)" -ForegroundColor Red
      throw
    }
  }

  Write-Host ""
  Write-Host "Smoke tests passed." -ForegroundColor Green
}

if ($WithoutCatalog) {
  $withCatalogEnabled = $false
} else {
  $withCatalogEnabled = $true
}

$repoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $repoRoot

Write-Step "Validating required tools"
if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
  throw "Docker CLI not found. Install Docker Desktop and retry."
}

try {
  docker version *> $null
  if ($LASTEXITCODE -ne 0) {
    throw "docker version failed with exit code $LASTEXITCODE."
  }
} catch {
  throw "Docker daemon is not available. Start Docker Desktop and retry."
}

if (-not (Test-Path ".env")) {
  Write-Step "Creating .env from .env.example"
  Copy-Item ".env.example" ".env"
}

if (-not $SkipBuild) {
  Write-Step "Building service images (api, platform, ui)"
  Invoke-ExternalCommand -Executable "docker" -Arguments @("compose", "build", "api", "platform", "ui") -ErrorMessage "Failed to build Docker images."
}

Write-Step "Starting base stack (postgres, api, ui)"
Invoke-ExternalCommand -Executable "docker" -Arguments @("compose", "up", "-d", "postgres", "api", "ui") -ErrorMessage "Failed to start base stack."

if ($withCatalogEnabled) {
  Write-Step "Starting optional Amundsen catalog stack"
  Invoke-ExternalCommand -Executable "docker" -Arguments @("compose", "-f", "catalog/docker-compose.amundsen.yml", "up", "-d") -ErrorMessage "Failed to start Amundsen catalog stack."
  Write-Step "Waiting for Amundsen readiness at http://localhost:5000"
  if (-not (Wait-HttpOk -Url "http://localhost:5000" -TimeoutSec 240)) {
    throw "Amundsen frontend did not become ready within timeout."
  }
}

Write-Step "Waiting for API readiness at http://localhost:8000/health"
if (-not (Wait-HttpOk -Url "http://localhost:8000/health" -TimeoutSec 180)) {
  throw "API did not become ready within timeout."
}

Write-Step "Running governance pipeline (Prefect flow)"
Invoke-ExternalCommand -Executable "docker" -Arguments @("compose", "--profile", "pipeline", "run", "--rm", "platform") -ErrorMessage "Governance pipeline execution failed."

Write-Step "Executing smoke tests against live API"
Invoke-SmokeTest -BaseUrl "http://localhost:8000/api/v1" -Username "admin" -Password "change-me"

Write-Step "Environment is ready"
Write-Host "UI:            http://localhost:5173" -ForegroundColor Yellow
Write-Host "API docs:      http://localhost:8000/docs" -ForegroundColor Yellow
if ($withCatalogEnabled) {
  Write-Host "Amundsen:      http://localhost:5000" -ForegroundColor Yellow
}
Write-Host ""
Write-Host "To watch API logs:    docker compose logs -f api" -ForegroundColor DarkCyan
Write-Host "To watch pipeline:    docker compose --profile pipeline run --rm platform" -ForegroundColor DarkCyan
Write-Host "To stop everything:   docker compose down" -ForegroundColor DarkCyan
if ($withCatalogEnabled) {
  Write-Host "Stop catalog stack:   docker compose -f catalog/docker-compose.amundsen.yml down" -ForegroundColor DarkCyan
}
