from __future__ import annotations

import re
from typing import Iterable

import pandas as pd

from governance_suite.contracts import PiiFinding

EMAIL_REGEX = re.compile(r"\b[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[A-Za-z]{2,}\b")
PHONE_REGEX = re.compile(r"\+?\d[\d\-\s()]{8,}\d")
NAME_HINT_COLUMNS = {"customer_name", "name", "full_name"}


def scan_dataframe_for_pii(df: pd.DataFrame, dataset_name: str = "raw_orders") -> list[PiiFinding]:
    findings: list[PiiFinding] = []
    analyzer = _build_presidio_engine()
    for column in df.columns:
        sample_values = [str(v) for v in df[column].dropna().astype(str).head(200)]
        if not sample_values:
            continue
        findings.extend(_regex_findings(column, sample_values, dataset_name))
        if analyzer:
            findings.extend(_presidio_findings(analyzer, column, sample_values, dataset_name))
    return _deduplicate(findings)


def _regex_findings(column: str, values: Iterable[str], dataset_name: str) -> list[PiiFinding]:
    findings: list[PiiFinding] = []
    for value in values:
        if EMAIL_REGEX.search(value):
            findings.append(
                PiiFinding(
                    dataset=dataset_name,
                    column_name=column,
                    entity_type="EMAIL_ADDRESS",
                    confidence=0.99,
                    sample_value=value,
                    source="regex",
                )
            )
        if PHONE_REGEX.search(value):
            findings.append(
                PiiFinding(
                    dataset=dataset_name,
                    column_name=column,
                    entity_type="PHONE_NUMBER",
                    confidence=0.94,
                    sample_value=value,
                    source="regex",
                )
            )
    if column.lower() in NAME_HINT_COLUMNS and values:
        first = next(iter(values))
        findings.append(
            PiiFinding(
                dataset=dataset_name,
                column_name=column,
                entity_type="PERSON",
                confidence=0.9,
                sample_value=first,
                source="heuristic",
            )
        )
    return findings


def _build_presidio_engine():
    try:
        import spacy
        from presidio_analyzer import AnalyzerEngine

        # Avoid expensive error spam when spaCy models are unavailable in lightweight setups.
        spacy.load("en_core_web_sm")
        return AnalyzerEngine()
    except Exception:
        return None


def _presidio_findings(analyzer, column: str, values: Iterable[str], dataset_name: str) -> list[PiiFinding]:
    try:
        findings: list[PiiFinding] = []
        for value in list(values)[:20]:
            results = analyzer.analyze(text=value, language="en")
            for result in results:
                findings.append(
                    PiiFinding(
                        dataset=dataset_name,
                        column_name=column,
                        entity_type=result.entity_type,
                        confidence=float(result.score),
                        sample_value=value,
                        source="presidio",
                    )
                )
        return findings
    except Exception:
        return []


def _deduplicate(findings: list[PiiFinding]) -> list[PiiFinding]:
    deduped: dict[tuple[str, str, str, str], PiiFinding] = {}
    for finding in findings:
        key = (
            finding.dataset,
            finding.column_name,
            finding.entity_type,
            finding.sample_value,
        )
        if key not in deduped or deduped[key].confidence < finding.confidence:
            deduped[key] = finding
    return list(deduped.values())
