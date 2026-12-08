import asyncio
from unittest.mock import patch
from uuid import uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.issuer_auth import authenticated_issuer_actor
from app.application.issuer_reports.context import Role


def test_auth_dependency_verifies_user_and_loads_global_and_issuer_roles(monkeypatch):
    actor_id = str(uuid4())
    monkeypatch.setenv("SUPABASE_URL", "https://project.supabase.co")
    monkeypatch.setenv("SUPABASE_ANON_KEY", "anon-test")
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "service-test")

    class Response:
        def __init__(self, status_code, payload):
            self.status_code = status_code
            self._payload = payload
        def json(self):
            return self._payload

    class Client:
        async def __aenter__(self):
            return self
        async def __aexit__(self, *args):
            return None
        async def get(self, url, *, headers, params=None):
            if url.endswith("/auth/v1/user"):
                assert headers["Authorization"] == "Bearer user-jwt"
                return Response(200, {"id": actor_id, "user_metadata": {"role": "data_admin"}})
            assert headers["Authorization"] == "Bearer service-test"
            return Response(200, [{"role": "analyst", "issuer_code": None}, {"role": "reviewer", "issuer_code": "TBL"}])

    async def run():
        with patch("app.api.issuer_auth.httpx.AsyncClient", return_value=Client()):
            request = type("Request", (), {"headers": {}})()
            credentials = type("Credentials", (), {"scheme": "Bearer", "credentials": "user-jwt"})()
            return await authenticated_issuer_actor(request, credentials)

    actor = asyncio.run(run())
    assert actor.actor_id == actor_id
    assert actor.roles == frozenset({Role.ANALYST})
    assert actor.issuer_roles == (("TBL", Role.REVIEWER),)
    assert actor.has_any_role_for_issuer({Role.REVIEWER}, "TBL")
    assert not actor.has_any_role_for_issuer({Role.REVIEWER}, "NMB")
    assert actor.correlation_id == f"req-{actor_id}"


def test_issuer_report_routes_fail_closed_without_durable_service():
    from app.api.issuer_reports import router
    app = FastAPI()
    app.include_router(router)
    app.state.issuer_report_service = None
    app.dependency_overrides[authenticated_issuer_actor] = lambda: None
    client = TestClient(app)
    response = client.get(f"/api/v1/issuer-reports/{uuid4()}")
    assert response.status_code == 503
