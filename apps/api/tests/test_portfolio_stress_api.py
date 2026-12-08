from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app, headers={"x-tei-api-key": "test-service-secret"})


def test_hypothetical_portfolio_stress_endpoint_returns_decimal_strings() -> None:
    response = client.post(
        "/api/v1/calculations/portfolio/stress",
        json={
            "scenario_id": "market-down-20",
            "scenario_name": "Broad market decline",
            "scenario_type": "hypothetical",
            "portfolio_value": "1000000",
            "weights": {"TBL": "0.6", "NMB": "0.4"},
            "asset_shocks": {"TBL": "-0.20", "NMB": "-0.10"},
            "assumption_notes": "Illustrative analyst assumptions.",
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["calculation"] == "portfolio_stress"
    assert payload["result"]["total_profit_loss"] == "-160000.000"
    assert payload["result"]["stressed_portfolio_value"] == "840000.000"
    assert payload["result"]["portfolio_return"] == "-0.160"
    assert payload["result"]["asset_impacts"][0]["profit_loss"] == "-120000.000"


def test_historical_portfolio_stress_requires_source_reference() -> None:
    response = client.post(
        "/api/v1/calculations/portfolio/stress",
        json={
            "scenario_id": "historical-event",
            "scenario_name": "Observed event",
            "scenario_type": "historical",
            "portfolio_value": "100",
            "weights": {"A": "1"},
            "asset_shocks": {"A": "-0.1"},
        },
    )

    assert response.status_code == 422
    assert "source_reference" in response.json()["detail"]


def test_portfolio_stress_rejects_mismatched_asset_ids() -> None:
    response = client.post(
        "/api/v1/calculations/portfolio/stress",
        json={
            "scenario_id": "mismatch",
            "scenario_name": "Mismatched assets",
            "scenario_type": "hypothetical",
            "portfolio_value": "100",
            "weights": {"A": "0.5", "B": "0.5"},
            "asset_shocks": {"A": "-0.1"},
            "assumption_notes": "Test",
        },
    )

    assert response.status_code == 422
    assert "asset IDs do not match" in response.json()["detail"]
