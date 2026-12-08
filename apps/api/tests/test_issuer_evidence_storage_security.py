from unittest.mock import patch

import pytest

from app.application.issuer_reports.supabase_storage import SupabasePrivateEvidenceStore


class Response:
    def __init__(self, status_code, payload=None):
        self.status_code = status_code
        self.payload = payload or {}
    def json(self):
        return self.payload


def configured_store(monkeypatch, scan=lambda content: True):
    monkeypatch.setenv("SUPABASE_URL", "https://project.supabase.co")
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "service-key")
    return SupabasePrivateEvidenceStore(malware_scan=scan)


def test_evidence_upload_rejects_public_bucket_before_object_write(monkeypatch):
    store = configured_store(monkeypatch)
    with patch("app.application.issuer_reports.supabase_storage.httpx.get",
               return_value=Response(200, {"public": True})), \
         patch("app.application.issuer_reports.supabase_storage.httpx.request") as request:
        with pytest.raises(RuntimeError, match="must be private"):
            store.put("evidence/report/id", b"clean content")
        request.assert_not_called()


def test_evidence_upload_requires_explicit_clean_scan_and_private_bucket(monkeypatch):
    store = configured_store(monkeypatch)
    with patch("app.application.issuer_reports.supabase_storage.httpx.get",
               return_value=Response(200, {"public": False})) as bucket_get, \
         patch("app.application.issuer_reports.supabase_storage.httpx.request",
               return_value=Response(200)) as object_request:
        store.put("evidence/report/id", b"clean content")
        bucket_get.assert_called_once()
        object_request.assert_called_once()
        assert "/object/tei-evidence-private/evidence/report/id" in object_request.call_args.args[1]


def test_evidence_upload_rejects_infected_file_before_storage(monkeypatch):
    store = configured_store(monkeypatch, scan=lambda content: False)
    with patch("app.application.issuer_reports.supabase_storage.httpx.get") as bucket_get, \
         patch("app.application.issuer_reports.supabase_storage.httpx.request") as object_request:
        with pytest.raises(RuntimeError, match="malware scanning"):
            store.put("evidence/report/id", b"infected")
        bucket_get.assert_not_called()
        object_request.assert_not_called()


def test_evidence_upload_fails_closed_when_scanner_is_not_configured(monkeypatch):
    monkeypatch.setenv("SUPABASE_URL", "https://project.supabase.co")
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "service-key")
    monkeypatch.delenv("TEI_CLAMD_HOST", raising=False)
    store = SupabasePrivateEvidenceStore()
    with pytest.raises(RuntimeError, match="malware scanner"):
        store.put("evidence/report/id", b"content")
