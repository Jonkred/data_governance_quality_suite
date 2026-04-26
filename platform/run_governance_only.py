from __future__ import annotations

import argparse

from governance_suite.flows.main import run_governance_only_suite


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run governance-only checks (quality, PII, compliance, catalog, benchmark).",
    )
    parser.add_argument(
        "--skip-catalog",
        action="store_true",
        help="Skip catalog synchronization step.",
    )
    parser.add_argument(
        "--skip-benchmark",
        action="store_true",
        help="Skip benchmark evidence generation step.",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    run_governance_only_suite(
        skip_catalog=args.skip_catalog,
        skip_benchmark=args.skip_benchmark,
    )
