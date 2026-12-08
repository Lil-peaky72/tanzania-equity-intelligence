from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.domains.governance.evidence import (
    EvidenceArtifact,
    ExtractionMethod,
    ExtractionRun,
    ExtractionStatus,
    SourceRightsStatus,
)


NOW = datetime(2026, 12, 7, 12, 0, tzinfo=UTC)
HASH = "a" * 64


def make_artifact(**overrides: object) -> EvidenceArtifact:
    values: dict[str, object] = {
        "source_name": "Bank of Tanzania",
        "title": "Government securities auction results",
        "media_type": "application/pdf",
        "byte_size": 2048,
        "sha256": HASH,
        "private_storage_key": "source-documents/2026/auction-001.pdf",
        "source_url": "https://www.bot.go.tz/example.pdf",
        "published_at": NOW,
        "retrieved_at": NOW,
        "rights_status": SourceRightsStatus.UNASSESSED,
    }
    values.update(overrides)
    return EvidenceArtifact(**values)


def test_evidence_artifact_requires_hash_and_private_storage_key() -> None:
    artifact = make_artifact()
    assert artifact.sha256 == HASH
    assert artifact.rights_status is SourceRightsStatus.UNASSESSED


def test_invalid_hash_is_rejected() -> None:
    with pytest.raises(ValidationError):
        make_artifact(sha256="not-a-sha256")


def test_storage_key_cannot_traverse_parent_directories() -> None:
    with pytest.raises(ValidationError, match="relative opaque storage key"):
        make_artifact(private_storage_key="../public/report.pdf")


def test_source_rights_are_not_assumed() -> None:
    artifact = make_artifact()
    assert artifact.rights_status is SourceRightsStatus.UNASSESSED


def test_evidence_publication_cannot_follow_retrieval() -> None:
    with pytest.raises(ValidationError, match="cannot follow retrieved_at"):
        make_artifact(retrieved_at=NOW - timedelta(minutes=1))


def test_completed_extraction_requires_completion_timestamp() -> None:
    with pytest.raises(ValidationError, match="requires completed_at"):
        ExtractionRun(
            evidence_artifact_id=uuid4(),
            method=ExtractionMethod.PDF_TEXT,
            extractor_name="tei-pdf-parser",
            extractor_version="0.1.0",
            initiated_by="system",
            started_at=NOW,
            status=ExtractionStatus.COMPLETED,
        )


def test_failed_extraction_requires_reason() -> None:
    with pytest.raises(ValidationError, match="requires failure_reason"):
        ExtractionRun(
            evidence_artifact_id=uuid4(),
            method=ExtractionMethod.OCR,
            extractor_name="tei-ocr",
            extractor_version="0.1.0",
            initiated_by="analyst-01",
            started_at=NOW,
            completed_at=NOW + timedelta(minutes=1),
            status=ExtractionStatus.FAILED,
        )


def test_extraction_completion_cannot_precede_start() -> None:
    with pytest.raises(ValidationError, match="cannot precede"):
        ExtractionRun(
            evidence_artifact_id=uuid4(),
            method=ExtractionMethod.API,
            extractor_name="bot-adapter",
            extractor_version="0.1.0",
            initiated_by="system",
            started_at=NOW,
            completed_at=NOW - timedelta(minutes=1),
            status=ExtractionStatus.COMPLETED,
        )


def test_valid_extraction_records_lineage() -> None:
    artifact = make_artifact()
    run = ExtractionRun(
        evidence_artifact_id=artifact.id,
        method=ExtractionMethod.PDF_TEXT,
        extractor_name="tei-pdf-parser",
        extractor_version="0.1.0",
        initiated_by="analyst-01",
        started_at=NOW,
        completed_at=NOW + timedelta(minutes=1),
        status=ExtractionStatus.COMPLETED,
        output_sha256=HASH,
    )
    assert run.evidence_artifact_id == artifact.id


def test_storage_key_rejects_windows_path_separators() -> None:
    with pytest.raises(ValidationError, match="relative opaque storage key"):
        make_artifact(private_storage_key=r"source-documents\\..\\report.pdf")


def test_source_url_must_be_valid_http_url() -> None:
    with pytest.raises(ValidationError):
        make_artifact(source_url="javascript:alert(1)")



def test_assessed_rights_require_actor_timestamp_and_basis() -> None:
    with pytest.raises(ValidationError, match="requires rights_assessed_by"):
        make_artifact(rights_status=SourceRightsStatus.PERMITTED)


def test_assessed_rights_record_complete_provenance() -> None:
    artifact = make_artifact(
        rights_status=SourceRightsStatus.PERMITTED,
        rights_notes="Issuer publication terms permit internal analytical use.",
        rights_assessed_by="rights-reviewer-01",
        rights_assessed_at=NOW + timedelta(minutes=5),
    )
    assert artifact.rights_status is SourceRightsStatus.PERMITTED
    assert artifact.rights_assessed_by == "rights-reviewer-01"


def test_unassessed_rights_cannot_claim_assessment_metadata() -> None:
    with pytest.raises(ValidationError, match="cannot include assessment metadata"):
        make_artifact(rights_assessed_by="reviewer-01")


def test_rights_assessment_timestamp_must_be_timezone_aware() -> None:
    with pytest.raises(ValidationError, match="timezone-aware"):
        make_artifact(
            rights_status=SourceRightsStatus.RESTRICTED,
            rights_notes="Internal use only.",
            rights_assessed_by="reviewer-01",
            rights_assessed_at=datetime(2026, 12, 7, 12, 5),
        )


def test_rights_assessment_cannot_precede_source_retrieval() -> None:
    with pytest.raises(ValidationError, match="cannot precede retrieved_at"):
        make_artifact(
            rights_status=SourceRightsStatus.PROHIBITED,
            rights_notes="Terms prohibit storage.",
            rights_assessed_by="reviewer-01",
            rights_assessed_at=NOW - timedelta(minutes=1),
        )
