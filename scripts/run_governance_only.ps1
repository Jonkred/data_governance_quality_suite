param(
  [switch]$SkipCatalog,
  [switch]$SkipBenchmark
)

$args = @("compose", "--profile", "pipeline", "run", "--rm", "platform", "python", "run_governance_only.py")

if ($SkipCatalog) {
  $args += "--skip-catalog"
}

if ($SkipBenchmark) {
  $args += "--skip-benchmark"
}

docker @args
