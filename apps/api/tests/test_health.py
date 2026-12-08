from datetime import date
from decimal import Decimal

from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app, headers={"x-tei-api-key": "test-service-secret"})


def test_health_returns_service_status() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["service"] == "tei-api"
    assert payload["version"] == "0.1.0"
    assert payload["timestamp"].endswith(("Z", "+00:00"))


def test_capm_endpoint_preserves_decimal_precision_as_strings() -> None:
    response = client.post(
        "/api/v1/calculations/capm",
        json={
            "risk_free_rate": "0.1175",
            "beta": "0.95",
            "equity_risk_premium": "0.0678",
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["calculation"] == "capm"
    assert payload["methodology_version"] == "1.0.0"
    assert payload["result"]["cost_of_equity"] == "0.181910"


def test_dcf_endpoint_returns_a_versioned_result() -> None:
    response = client.post(
        "/api/v1/calculations/dcf",
        json={
            "forecast_free_cash_flows": ["100", "110", "120"],
            "wacc": "0.15",
            "terminal_growth_rate": "0.04",
            "net_debt": "50",
            "diluted_shares": "100",
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["calculation"] == "dcf"
    assert payload["result"]["value_per_share"] is not None
    assert isinstance(payload["result"]["value_per_share"], str)


def test_invalid_dcf_assumptions_return_structured_422() -> None:
    response = client.post(
        "/api/v1/calculations/dcf",
        json={
            "forecast_free_cash_flows": ["100"],
            "wacc": "0.04",
            "terminal_growth_rate": "0.05",
            "net_debt": "0",
            "diluted_shares": "100",
        },
    )

    assert response.status_code == 422
    assert "WACC must be greater than terminal growth rate" in response.json()["detail"]


def test_unknown_fields_are_rejected() -> None:
    response = client.post(
        "/api/v1/calculations/capm",
        json={
            "risk_free_rate": "0.1",
            "beta": "1",
            "equity_risk_premium": "0.06",
            "invented_default": "0",
        },
    )

    assert response.status_code == 422


def test_bond_price_endpoint_requires_explicit_convention_and_dates() -> None:
    response = client.post(
        "/api/v1/calculations/fixed-income/bond-price",
        json={
            "settlement_date": date(2026, 1, 1).isoformat(),
            "cash_flows": [
                {"payment_date": "2027-01-01", "amount": "110"},
            ],
            "annual_effective_yield": "0.10",
            "convention": "ACT/365F",
        },
    )

    assert response.status_code == 200
    result = response.json()["result"]
    assert result["dirty_price"] == "100"
    assert result["day_count_convention"] == "ACT/365F"


def test_bond_endpoint_rejects_unbounded_cashflow_payload() -> None:
    response = client.post(
        "/api/v1/calculations/fixed-income/bond-price",
        json={
            "settlement_date": "2026-01-01",
            "cash_flows": [],
            "annual_effective_yield": "0.1",
            "convention": "ACT/365F",
            "unexpected": True,
        },
    )

    assert response.status_code == 422


def test_calculation_api_rejects_missing_service_credential() -> None:
    unauthenticated = TestClient(app)
    response = unauthenticated.post(
        "/api/v1/calculations/capm",
        json={
            "risk_free_rate": "0.1",
            "beta": "1",
            "equity_risk_premium": "0.06",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid or missing calculation service credential."


def test_calculation_api_fails_closed_when_service_secret_is_unconfigured(monkeypatch) -> None:
    monkeypatch.delenv("TEI_API_SHARED_SECRET")
    unauthenticated = TestClient(app, headers={"x-tei-api-key": "test-service-secret"})
    response = unauthenticated.post(
        "/api/v1/calculations/capm",
        json={
            "risk_free_rate": "0.1",
            "beta": "1",
            "equity_risk_premium": "0.06",
        },
    )

    assert response.status_code == 503
    assert "not configured" in response.json()["detail"]


def test_health_remains_available_without_service_credential() -> None:
    unauthenticated = TestClient(app)
    response = unauthenticated.get("/health")

    assert response.status_code == 200


def test_calculation_request_rejects_non_finite_decimal_at_boundary() -> None:
    response = client.post(
        "/api/v1/calculations/capm",
        json={
            "risk_free_rate": "NaN",
            "beta": "1",
            "equity_risk_premium": "0.06",
        },
    )

    assert response.status_code == 422
    assert response.json()["detail"][0]["type"] == "finite_number"
    assert response.json()["detail"][0]["loc"] == ["body", "risk_free_rate"]


def test_calculation_api_rejects_non_ascii_service_credential_without_server_error() -> None:
    malformed = TestClient(app, headers={"x-tei-api-key": b"\\xe9"})
    response = malformed.post(
        "/api/v1/calculations/capm",
        json={
            "risk_free_rate": "0.1",
            "beta": "1",
            "equity_risk_premium": "0.06",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid or missing calculation service credential."


def test_reproducible_dcf_endpoint_returns_hash_addressed_provenance() -> None:
    request = {
        "forecast_free_cash_flows": ["100", "120", "140"],
        "wacc": "0.10",
        "terminal_growth_rate": "0.03",
        "net_debt": "50",
        "diluted_shares": "10",
        "valuation_date": "2026-12-08",
        "currency_code": "TZS",
    }
    first = client.post("/api/v1/calculations/dcf/reproducible", json=request)
    second = client.post("/api/v1/calculations/dcf/reproducible", json=request)

    assert first.status_code == 200
    payload = first.json()
    assert payload["calculation"] == "dcf"
    assert payload["result"]["value_per_share"] is not None
    provenance = payload["provenance"]
    assert provenance["valuation_date"] == "2026-12-08"
    assert provenance["currency_code"] == "TZS"
    assert len(provenance["input_sha256"]) == 64
    assert len(provenance["result_sha256"]) == 64
    assert provenance["input_sha256"] == second.json()["provenance"]["input_sha256"]
    assert provenance["result_sha256"] == second.json()["provenance"]["result_sha256"]
