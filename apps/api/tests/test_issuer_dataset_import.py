from datetime import datetime, timezone
from decimal import Decimal

import pytest

from app.domains.governance.issuer_dataset_import import (
    IssuerDatasetImportError,
    import_issuer_financial_dataset,
)

UTC = timezone.utc
RETRIEVED = datetime(2026, 12, 8, 8, tzinfo=UTC)
SUBMITTED = datetime(2026, 12, 8, 9, tzinfo=UTC)


def dataset():
    return {
        "dataset_id": "pilot",
        "status": "research_capture_not_approved_for_publication",
        "reporting_period": "FY2025",
        "currency": "TZS",
        "issuers": [{
            "issuer_code": "TST",
            "issuer_name": "Test Issuer Plc",
            "source": {
                "title": "Test Annual Report 2025",
                "publisher": "Test Issuer Plc",
                "url": "https://example.com/report.pdf",
            },
            "facts": [
                {
                    "metric": "profit_after_tax",
                    "value": "123.45",
                    "unit": "TZS billion",
                    "scope": "group",
                    "source_locator": "page 42, profit or loss",
                },
                {
                    "metric": "return_on_equity",
                    "value": "18.2",
                    "unit": "percent",
                    "scope": "group",
                    "source_locator": "page 8, key ratios",
                },
            ],
        }],
    }


def test_import_creates_pending_candidates_with_source_and_period_lineage():
    candidates = import_issuer_financial_dataset(
        dataset(),
        submitted_by="research-analyst",
        submitted_at=SUBMITTED,
        retrieved_at=RETRIEVED,
    )
    assert len(candidates) == 2
    profit, roe = candidates
    assert profit.concept_code == "PROFIT_AFTER_TAX"
    assert profit.value == Decimal("123.45")
    assert profit.currency_code == "TZS"
    assert profit.scale == "billion"
    assert profit.period_start.isoformat() == "2025-01-01"
    assert profit.period_end.isoformat() == "2025-12-31"
    assert profit.source.locator == "page 42, profit or loss"
    assert profit.source.publication_date is None
    assert profit.source.retrieved_at == RETRIEVED
    assert profit.submitted_by == "research-analyst"
    assert roe.currency_code is None
    assert roe.scale == "percent"


def test_import_does_not_accept_approved_or_unlabelled_dataset():
    payload = dataset()
    payload["status"] = "approved"
    with pytest.raises(IssuerDatasetImportError, match="unapproved"):
        import_issuer_financial_dataset(
            payload,
            submitted_by="analyst",
            submitted_at=SUBMITTED,
            retrieved_at=RETRIEVED,
        )


@pytest.mark.parametrize(
    "field,value,message",
    [
        ("reporting_period", "2025", "FY followed by four digits"),
        ("currency", "tzs", "three-letter uppercase"),
        ("issuers", [], "non-empty issuers"),
    ],
)
def test_import_rejects_invalid_dataset_envelope(field, value, message):
    payload = dataset()
    payload[field] = value
    with pytest.raises(IssuerDatasetImportError, match=message):
        import_issuer_financial_dataset(
            payload,
            submitted_by="analyst",
            submitted_at=SUBMITTED,
            retrieved_at=RETRIEVED,
        )


def test_import_rejects_duplicate_metric_and_non_decimal_values():
    payload = dataset()
    payload["issuers"][0]["facts"].append(payload["issuers"][0]["facts"][0])
    with pytest.raises(IssuerDatasetImportError, match="Duplicate metric"):
        import_issuer_financial_dataset(
            payload,
            submitted_by="analyst",
            submitted_at=SUBMITTED,
            retrieved_at=RETRIEVED,
        )

    payload = dataset()
    payload["issuers"][0]["facts"][0]["value"] = 123.45
    with pytest.raises(IssuerDatasetImportError, match="decimal string"):
        import_issuer_financial_dataset(
            payload,
            submitted_by="analyst",
            submitted_at=SUBMITTED,
            retrieved_at=RETRIEVED,
        )


def test_import_requires_explicit_timezone_aware_ordered_timestamps():
    with pytest.raises(IssuerDatasetImportError, match="timezone-aware"):
        import_issuer_financial_dataset(
            dataset(),
            submitted_by="analyst",
            submitted_at=datetime(2026, 12, 8, 9),
            retrieved_at=RETRIEVED,
        )
    with pytest.raises(IssuerDatasetImportError, match="cannot follow"):
        import_issuer_financial_dataset(
            dataset(),
            submitted_by="analyst",
            submitted_at=RETRIEVED,
            retrieved_at=SUBMITTED,
        )


@pytest.mark.parametrize(
    "unit,expected_currency,expected_scale",
    [
        ("TZS billion", "TZS", "billion"),
        ("TZS million", "TZS", "million"),
        ("TZS per share", "TZS", "per_share"),
        ("percent", None, "percent"),
    ],
)
def test_import_maps_only_explicitly_supported_units(unit, expected_currency, expected_scale):
    payload = dataset()
    payload["issuers"][0]["facts"][0]["unit"] = unit
    candidate = import_issuer_financial_dataset(
        payload,
        submitted_by="analyst",
        submitted_at=SUBMITTED,
        retrieved_at=RETRIEVED,
    )[0]
    assert candidate.currency_code == expected_currency
    assert candidate.scale == expected_scale


@pytest.mark.parametrize(
    "unit",
    [
        "USD million",
        "TZS billions",
        "TZS thousand",
        "shares",
        "percent ",
        "unknown",
    ],
)
def test_import_rejects_unknown_mismatched_or_ambiguous_units(unit):
    payload = dataset()
    payload["issuers"][0]["facts"][0]["unit"] = unit
    with pytest.raises(IssuerDatasetImportError, match="unsupported measurement unit"):
        import_issuer_financial_dataset(
            payload,
            submitted_by="analyst",
            submitted_at=SUBMITTED,
            retrieved_at=RETRIEVED,
        )


def test_import_rejects_units_that_conflict_with_dataset_currency():
    payload = dataset()
    payload["currency"] = "TZS"
    payload["issuers"][0]["facts"][0]["unit"] = "USD million"
    with pytest.raises(IssuerDatasetImportError, match="unsupported measurement unit"):
        import_issuer_financial_dataset(
            payload,
            submitted_by="analyst",
            submitted_at=SUBMITTED,
            retrieved_at=RETRIEVED,
        )
