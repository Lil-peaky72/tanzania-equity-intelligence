import json
from datetime import datetime, timezone
from pathlib import Path

from app.domains.governance.issuer_dataset_import import import_issuer_financial_dataset

UTC = timezone.utc
DATA_DIR = Path(__file__).resolve().parents[3] / "data" / "reference"
DATASETS = {
    "FY2020": ("issuer-financial-facts-fy2020.json", 43),
    "FY2021": ("issuer-financial-facts-fy2021.json", 42),
    "FY2022": ("issuer-financial-facts-fy2022.json", 46),
    "FY2023": ("issuer-financial-facts-fy2023.json", 41),
    "FY2024 core": ("issuer-financial-facts-fy2024.json", 14),
    "FY2024 TCC/DCB": ("issuer-financial-facts-fy2024-addendum-tcc-dcb.json", 14),
    "FY2025 core": ("issuer-financial-facts-fy2025.json", 27),
    "FY2025 TCC/DCB": ("issuer-financial-facts-fy2025-addendum-tcc-dcb.json", 15),
}


def import_dataset(filename):
    payload = json.loads((DATA_DIR / filename).read_text(encoding="utf-8"))
    candidates = import_issuer_financial_dataset(
        payload,
        submitted_by="historical-data-validation-test",
        submitted_at=datetime(2026, 12, 8, 9, tzinfo=UTC),
        retrieved_at=datetime(2026, 12, 8, 8, tzinfo=UTC),
    )
    return payload, candidates


def test_historical_issuer_financial_datasets_are_importable():
    for label, (filename, expected_count) in DATASETS.items():
        payload, candidates = import_dataset(filename)
        year = int(payload["reporting_period"][2:])
        assert len(candidates) == expected_count, label
        assert {candidate.period_start.year for candidate in candidates} == {year}
        assert {candidate.period_end.year for candidate in candidates} == {year}
        assert all(candidate.source.publication_date is None for candidate in candidates)


def test_five_issuer_panel_is_complete_for_fy2024_and_fy2025():
    expected_issuers = {"CRDB", "NMB", "TBL", "TCC", "DCB"}
    for year in (2024, 2025):
        core, _ = import_dataset(f"issuer-financial-facts-fy{year}.json")
        addendum, _ = import_dataset(f"issuer-financial-facts-fy{year}-addendum-tcc-dcb.json")
        core_codes = {issuer["issuer_code"] for issuer in core["issuers"]}
        addendum_codes = {issuer["issuer_code"] for issuer in addendum["issuers"]}
        assert core_codes.isdisjoint(addendum_codes)
        assert core_codes | addendum_codes == expected_issuers


def test_historical_dcb_losses_remain_negative():
    expected = {
        2021: ("issuer-financial-facts-fy2021.json", "-1644.06", "-2184.84"),
        2023: ("issuer-financial-facts-fy2023.json", "-3618.23", "-4593.95"),
        2024: ("issuer-financial-facts-fy2024-addendum-tcc-dcb.json", "-969.043", "-1715.308"),
        2025: ("issuer-financial-facts-fy2025-addendum-tcc-dcb.json", "-634.675", "-346.670"),
    }
    for _, (filename, expected_profit, expected_operating_result) in expected.items():
        payload = json.loads((DATA_DIR / filename).read_text(encoding="utf-8"))
        dcb = next(issuer for issuer in payload["issuers"] if issuer["issuer_code"] == "DCB")
        facts = {fact["metric"]: fact["value"] for fact in dcb["facts"]}
        profit_metric = "profit_for_year"
        operating_metric = "operating_income" if "operating_income" in facts else "profit_before_tax"
        assert facts[profit_metric] == expected_profit
        assert facts[operating_metric] == expected_operating_result
