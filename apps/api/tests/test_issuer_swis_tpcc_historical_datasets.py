import json
from datetime import datetime, timezone
from pathlib import Path

from app.domains.governance.issuer_dataset_import import import_issuer_financial_dataset

UTC = timezone.utc
DATA_DIR = Path(__file__).resolve().parents[3] / "data" / "reference"
EXPECTED = {
    ("SWIS", 2020): 7, ("SWIS", 2021): 7, ("SWIS", 2022): 9,
    ("SWIS", 2023): 9, ("SWIS", 2024): 8, ("SWIS", 2025): 8,
    ("TPCC", 2020): 8, ("TPCC", 2021): 8, ("TPCC", 2022): 8,
    ("TPCC", 2023): 8, ("TPCC", 2024): 8, ("TPCC", 2025): 8,
}


def load_dataset(ticker, year):
    path = DATA_DIR / f"issuer-financial-facts-fy{year}-{ticker.lower()}-addendum.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    candidates = import_issuer_financial_dataset(
        payload,
        submitted_by="historical-listed-issuer-validation-test",
        submitted_at=datetime(2026, 12, 8, 9, tzinfo=UTC),
        retrieved_at=datetime(2026, 12, 8, 8, tzinfo=UTC),
    )
    return payload, candidates


def test_swissport_and_tpcc_historical_datasets_are_importable():
    for (ticker, year), expected_count in EXPECTED.items():
        payload, candidates = load_dataset(ticker, year)
        assert payload["reporting_period"] == f"FY{year}"
        assert len(candidates) == expected_count
        assert {candidate.period_start.year for candidate in candidates} == {year}
        assert {candidate.period_end.year for candidate in candidates} == {year}
        assert all(candidate.source.publication_date is None for candidate in candidates)


def test_swissport_audited_fy2022_profit_overrides_chart_discrepancy():
    payload, _ = load_dataset("SWIS", 2022)
    facts = {fact["metric"]: fact["value"] for fact in payload["issuers"][0]["facts"]}
    assert facts["profit_for_year"] == "2606"
    assert facts["profit_before_tax"] == "3962"
    assert payload["issuers"][0]["source"]["scope"] == "Company"


def test_tpcc_reporting_scope_change_is_explicit():
    for year in range(2020, 2024):
        payload, _ = load_dataset("TPCC", year)
        assert payload["issuers"][0]["source"]["scope"] == "Company"
        assert all(fact["scope"] == "company" for fact in payload["issuers"][0]["facts"])
    for year in (2024, 2025):
        payload, _ = load_dataset("TPCC", year)
        assert payload["issuers"][0]["source"]["scope"] == "Group"
        assert all(fact["scope"] == "group" for fact in payload["issuers"][0]["facts"])


def test_tpcc_later_audited_fy2022_comparative_is_preserved():
    payload, _ = load_dataset("TPCC", 2022)
    facts = {fact["metric"]: fact["value"] for fact in payload["issuers"][0]["facts"]}
    assert facts["revenue"] == "501369.007"
    assert facts["gross_profit"] == "166464.002"
    assert facts["operating_profit"] == "138213.566"
    assert facts["profit_for_year"] == "97358.600"


def test_tpcc_and_swissport_negative_and_positive_earnings_are_preserved():
    expected = {
        ("SWIS", 2020): "-2587",
        ("SWIS", 2025): "6513",
        ("TPCC", 2020): "74676.370",
        ("TPCC", 2025): "52387.989",
    }
    for (ticker, year), value in expected.items():
        payload, _ = load_dataset(ticker, year)
        facts = {fact["metric"]: fact["value"] for fact in payload["issuers"][0]["facts"]}
        assert facts["profit_for_year"] == value
