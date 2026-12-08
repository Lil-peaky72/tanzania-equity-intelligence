import json
from datetime import datetime, timezone
from pathlib import Path

from app.domains.governance.issuer_dataset_import import import_issuer_financial_dataset

UTC = timezone.utc
DATA_DIR = Path(__file__).resolve().parents[3] / "data" / "reference"


def test_historical_issuer_financial_datasets_are_importable():
    expected_counts = {2020: 43, 2021: 42, 2022: 46, 2023: 41, '2024-addendum': 14}
    retrieved_at = datetime(2026, 12, 8, 8, tzinfo=UTC)
    submitted_at = datetime(2026, 12, 8, 9, tzinfo=UTC)

    for year, expected_count in expected_counts.items():
        path = (DATA_DIR / "issuer-financial-facts-fy2024-addendum-tcc-dcb.json") if year == "2024-addendum" else (DATA_DIR / f"issuer-financial-facts-fy{year}.json")
        payload = json.loads(path.read_text(encoding="utf-8"))
        candidates = import_issuer_financial_dataset(
            payload,
            submitted_by="historical-data-validation-test",
            submitted_at=submitted_at,
            retrieved_at=retrieved_at,
        )
        assert len(candidates) == expected_count
        expected_year = 2024 if year == "2024-addendum" else year
        assert {candidate.period_start.year for candidate in candidates} == {expected_year}
        assert {candidate.period_end.year for candidate in candidates} == {expected_year}
        assert all(candidate.source.publication_date is None for candidate in candidates)


def test_historical_dcb_losses_remain_negative():
    path = DATA_DIR / "issuer-financial-facts-fy2021.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    dcb = next(issuer for issuer in payload["issuers"] if issuer["issuer_code"] == "DCB")
    facts = {fact["metric"]: fact["value"] for fact in dcb["facts"]}
    assert facts["profit_for_year"] == "-1644.06"
    assert facts["operating_income"] == "-2184.84"
