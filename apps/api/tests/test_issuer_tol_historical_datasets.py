import json
from datetime import datetime, timezone
from pathlib import Path

from app.domains.governance.issuer_dataset_import import import_issuer_financial_dataset

UTC = timezone.utc
DATA_DIR = Path(__file__).resolve().parents[3] / "data" / "reference"
EXPECTED = {
    2020: 5,
    2021: 7,
    2022: 7,
    2023: 7,
    2024: 7,
    2025: 7,
}


def load_dataset(year):
    path = DATA_DIR / f"issuer-financial-facts-fy{year}-tol-gases-addendum.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    candidates = import_issuer_financial_dataset(
        payload,
        submitted_by="tol-historical-data-validation-test",
        submitted_at=datetime(2026, 12, 8, 9, tzinfo=UTC),
        retrieved_at=datetime(2026, 12, 8, 8, tzinfo=UTC),
    )
    return payload, candidates


def test_tol_gases_historical_datasets_are_importable():
    for year, expected_count in EXPECTED.items():
        payload, candidates = load_dataset(year)
        assert payload["reporting_period"] == f"FY{year}"
        assert len(candidates) == expected_count
        assert {candidate.period_start.year for candidate in candidates} == {year}
        assert {candidate.period_end.year for candidate in candidates} == {year}
        assert all(candidate.source.publication_date is None for candidate in candidates)


def test_tol_gases_scope_and_source_provenance_are_preserved():
    for year in EXPECTED:
        payload, _ = load_dataset(year)
        issuer = payload["issuers"][0]
        assert issuer["issuer_code"] == "TOL"
        assert issuer["source"]["scope"] == "Company"
        assert issuer["source"]["url"].startswith("https://")
        assert all(fact["scope"] == "company" for fact in issuer["facts"])
        assert all(fact["source_locator"] for fact in issuer["facts"])


def test_tol_gases_reported_losses_or_positive_results_are_not_recast():
    # These assertions protect the exact source-reported profit values.
    expected_profit = {
        2020: "2344.131",
        2021: "3294.631",
        2022: "3480.236",
        2023: "2710.023",
        2024: "2064.504",
        2025: "3975.244",
    }
    for year, expected in expected_profit.items():
        payload, _ = load_dataset(year)
        facts = {fact["metric"]: fact["value"] for fact in payload["issuers"][0]["facts"]}
        assert facts["profit_for_year"] == expected
