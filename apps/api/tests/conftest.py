import pytest


@pytest.fixture(autouse=True)
def calculation_service_secret(monkeypatch):
    monkeypatch.setenv("TEI_API_SHARED_SECRET", "test-service-secret")
