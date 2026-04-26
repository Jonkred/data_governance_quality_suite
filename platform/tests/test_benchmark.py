from governance_suite.evidence.benchmark import run_incident_benchmark


def test_benchmark_reproducible(settings):
    first = run_incident_benchmark(settings, sample_size=10, seed=7)
    second = run_incident_benchmark(settings, sample_size=10, seed=7)
    assert first.improvement_percent == second.improvement_percent
    assert first.baseline_minutes == second.baseline_minutes
