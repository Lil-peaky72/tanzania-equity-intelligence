from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.issuer_auth import authenticated_issuer_actor
from app.api.market_data import get_market_store, router
from app.application.issuer_reports.context import ActorContext, Role


def client_for(actor: ActorContext | None = None) -> TestClient:
    app = FastAPI()
    app.include_router(router)
    app.state.market_data_import_store = None
    app.dependency_overrides[get_market_store] = lambda: object()
    if actor is not None:
        app.dependency_overrides[authenticated_issuer_actor] = lambda: actor
    return TestClient(app)


def import_url(filename: str = "market.csv") -> str:
    return (
        "/api/v1/market-data/imports/csv"
        "?source_code=DSE_OFFICIAL"
        "&series_type=equity_daily_bar"
        f"&filename={filename}"
    )


def actor_with(*roles: Role) -> ActorContext:
    return ActorContext(
        actor_id="00000000-0000-4000-8000-000000000001",
        roles=frozenset(roles),
        correlation_id="market-data-auth-test",
    )


def test_market_import_requires_a_verified_bearer_identity():
    response = client_for().post(
        import_url(),
        content=b"instrument_code,trade_date\n",
        headers={"content-type": "text/csv"},
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "A valid bearer token is required."


def test_market_import_rejects_authenticated_non_admin_roles():
    response = client_for(actor_with(Role.ANALYST)).post(
        import_url(),
        content=b"instrument_code,trade_date\n",
        headers={"content-type": "text/csv"},
    )
    assert response.status_code == 403
    assert "global data_admin" in response.json()["detail"]


def test_market_import_rejects_unsupported_content_types_before_parsing():
    response = client_for(actor_with(Role.DATA_ADMIN)).post(
        import_url(),
        content=b"{\"rows\":[]}",
        headers={"content-type": "application/json"},
    )
    assert response.status_code == 415
    assert "Content-Type" in response.json()["detail"]


def test_market_import_requires_a_csv_filename():
    response = client_for(actor_with(Role.DATA_ADMIN)).post(
        import_url("market.xlsx"),
        content=b"workbook",
        headers={"content-type": "text/csv"},
    )
    assert response.status_code == 422
    assert "filename must end in .csv" in response.json()["detail"]


def test_market_import_rejects_empty_csv_body():
    response = client_for(actor_with(Role.DATA_ADMIN)).post(
        import_url(),
        content=b"",
        headers={"content-type": "text/csv"},
    )
    assert response.status_code == 422
    assert "CSV request body is empty" in response.json()["detail"]
