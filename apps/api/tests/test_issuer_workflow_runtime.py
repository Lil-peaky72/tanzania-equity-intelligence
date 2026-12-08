from fastapi.testclient import TestClient

from app import main as api_main


class ReadyWorkflowStore:
    def check_connection(self):
        return None


class ReadyEvidenceStore:
    def check_ready(self):
        return {"private_bucket": True, "malware_scanner": True}


def configure_ready(monkeypatch):
    store = ReadyWorkflowStore()
    evidence = ReadyEvidenceStore()
    monkeypatch.setattr(api_main, "workflow_store", store)
    monkeypatch.setattr(api_main, "evidence_store", evidence)
    api_main.app.state.issuer_workflow_store = store
    api_main.app.state.issuer_evidence_store = evidence
    api_main.app.state.issuer_report_service = object()


def test_readiness_returns_200_only_when_all_issuer_dependencies_are_ready(monkeypatch):
    configure_ready(monkeypatch)
    response = TestClient(api_main.app).get("/ready")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ready",
        "checks": {
            "workflow_service_configured": True,
            "postgres": True,
            "private_evidence_storage": True,
            "malware_scanner": True,
        },
    }


def test_readiness_fails_closed_when_postgres_is_unavailable(monkeypatch):
    configure_ready(monkeypatch)

    class OfflineStore:
        def check_connection(self):
            raise OSError("private connection detail must not be returned")

    monkeypatch.setattr(api_main, "workflow_store", OfflineStore())
    response = TestClient(api_main.app).get("/ready")
    assert response.status_code == 503
    assert response.json()["status"] == "not_ready"
    assert response.json()["checks"]["postgres"] is False
    assert "private connection detail" not in response.text


def test_readiness_fails_closed_when_scanner_or_bucket_is_not_ready(monkeypatch):
    configure_ready(monkeypatch)

    class UnsafeEvidenceStore:
        def check_ready(self):
            return {"private_bucket": True, "malware_scanner": False}

    monkeypatch.setattr(api_main, "evidence_store", UnsafeEvidenceStore())
    response = TestClient(api_main.app).get("/ready")
    assert response.status_code == 503
    assert response.json()["checks"]["malware_scanner"] is False


def test_readiness_fails_closed_when_workflow_service_is_not_configured(monkeypatch):
    configure_ready(monkeypatch)
    api_main.app.state.issuer_report_service = None
    response = TestClient(api_main.app).get("/ready")
    assert response.status_code == 503
    assert response.json()["checks"]["workflow_service_configured"] is False
