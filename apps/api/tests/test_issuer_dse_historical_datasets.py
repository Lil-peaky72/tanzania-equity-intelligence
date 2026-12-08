import json
from datetime import datetime, timezone
from pathlib import Path

from app.domains.governance.issuer_dataset_import import import_issuer_financial_dataset

UTC = timezone.utc
DATA_DIR = Path(__file__).resolve().parents[3] / "data" / "reference"
EXPECTED = {year: 5 for year in range(2020, 2026)}


def load_dataset(year):
    path = DATA_DIR / f"issuer-financial-facts-fy{year}-dse-addendum.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    candidates = import_issuer_financial_dataset(
        payload,
        submitted_by="dse-listed-issuer-validation-test",
        submitted_at=datetime(2026, 12, 8, 9, tzinfo=UTC),
        retrieved_at=datetime(2026, 12, 8, 8, tzinfo=UTC),
    )
    return payload, candidates


def test_dse_historical_datasets_are_importable():
    for year, expected_count in EXPECTED.items():
        payload, candidates = load_dataset(year)
        assert payload["reporting_period"] == f"FY{year}"
        assert len(candidates) == expected_count
        assert {candidate.period_start.year for candidate in candidates} == {year}
        assert {candidate.period_end.year for candidate in candidates} == {year}
        assert all(candidate.source.publication_date is None for candidate in candidates)


def test_dse_group_scope_and_source_provenance_are_preserved():
    for year in EXPECTED:
        payload, _ = load_dataset(year)
        issuer = payload["issuers"][0]
        assert issuer["issuer_code"] == "DSE"
        assert issuer["source"]["scope"] == "Group"
        assert issuer["source"]["url"].startswith("https://")
        assert all(fact["scope"] == "group" for fact in issuer["facts"])
        assert all(fact["source_locator"] for fact in issuer["facts"])


def test_dse_audited_profit_values_are_preserved():
    expected = {
        2020: ("4807.061", "4639.045"),
        2021: ("4037.031", "3997.196"),
        2022: ("4536", "4482.653"),
        2023: ("5833.072", "5696.071"),
        2024: ("4318.224", "4272.469"),
        2025: ("2633.801", "2348.346"),
    }
    for year, (pbt, pat) in expected.items():
        payload, _ = load_dataset(year)
        facts = {fact["metric"]: fact["value"] for fact in payload["issuers"][0]["facts"]}
        assert facts["profit_before_tax"] == pbt
        assert facts["profit_after_tax"] == pat
