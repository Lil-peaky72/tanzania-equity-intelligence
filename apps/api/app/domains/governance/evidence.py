from datetime import datetime
from enum import StrEnum
from typing import Annotated
from uuid import UUID, uuid4

from pydantic import Field, HttpUrl, field_validator, model_validator

from .models import EvidenceModel


class SourceRightsStatus(StrEnum):
    UNASSESSED = "unassessed"
    PERMITTED = "permitted"
    RESTRICTED = "restricted"
    PROHIBITED = "prohibited"


class SourceVerificationStatus(StrEnum):
    PENDING = "pending"
    VERIFIED = "verified"
    REJECTED = "rejected"


class ExtractionMethod(StrEnum):
    MANUAL = "manual"
    PDF_TEXT = "pdf_text"
    OCR = "ocr"
    HTML_PARSER = "html_parser"
    API = "api"
    CSV_IMPORT = "csv_import"


class ExtractionStatus(StrEnum):
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class EvidenceArtifact(EvidenceModel):
    """Metadata for a privately retained original file; file bytes live in object storage."""

    id: UUID = Field(default_factory=uuid4)
    source_name: Annotated[str, Field(min_length=2, max_length=200)]
    title: Annotated[str, Field(min_length=1, max_length=300)]
    media_type: Annotated[str, Field(pattern=r"^[a-zA-Z0-9.+-]+/[a-zA-Z0-9.+-]+$")]
    byte_size: Annotated[int, Field(gt=0)]
    sha256: Annotated[str, Field(pattern=r"^[a-fA-F0-9]{64}$")]
    private_storage_key: Annotated[str, Field(min_length=1, max_length=500)]
    source_url: HttpUrl | None = None
    published_at: datetime | None = None
    retrieved_at: datetime
    rights_status: SourceRightsStatus = SourceRightsStatus.UNASSESSED
    rights_notes: Annotated[str | None, Field(max_length=1000)] = None
    rights_assessed_by: Annotated[str | None, Field(min_length=1, max_length=200)] = None
    rights_assessed_at: datetime | None = None

    @field_validator("retrieved_at", "published_at", "rights_assessed_at")
    @classmethod
    def timestamps_must_be_timezone_aware(cls, value: datetime | None) -> datetime | None:
        if value is not None and (value.tzinfo is None or value.utcoffset() is None):
            raise ValueError("Evidence timestamps must include a timezone")
        return value

    @field_validator("private_storage_key")
    @classmethod
    def storage_key_must_be_opaque_relative_key(cls, value: str) -> str:
        if chr(92) in value or value.startswith("/") or ".." in value.split("/") or "." in value.split("/"):
            raise ValueError("private_storage_key must be a relative opaque storage key")
        return value

    @model_validator(mode="after")
    def publication_must_not_follow_retrieval(self) -> "EvidenceArtifact":
        if self.published_at is not None and self.published_at > self.retrieved_at:
            raise ValueError("published_at cannot follow retrieved_at")
        assessed = self.rights_status is not SourceRightsStatus.UNASSESSED
        assessment_fields = (self.rights_assessed_by, self.rights_assessed_at, self.rights_notes)
        if assessed and not all(assessment_fields):
            raise ValueError(
                "an assessed rights status requires rights_assessed_by, "
                "rights_assessed_at, and rights_notes"
            )
        if not assessed and any(assessment_fields):
            raise ValueError(
                "unassessed rights status cannot include assessment metadata"
            )
        if self.rights_assessed_at is not None and self.rights_assessed_at < self.retrieved_at:
            raise ValueError("rights_assessed_at cannot precede retrieved_at")
        return self


class ExtractionRun(EvidenceModel):
    """Lineage for a parser, OCR, API, CSV, or human extraction operation."""

    id: UUID = Field(default_factory=uuid4)
    evidence_artifact_id: UUID
    method: ExtractionMethod
    extractor_name: Annotated[str, Field(min_length=1, max_length=120)]
    extractor_version: Annotated[str, Field(min_length=1, max_length=80)]
    initiated_by: Annotated[str, Field(min_length=1, max_length=200)]
    started_at: datetime
    completed_at: datetime | None = None
    status: ExtractionStatus
    output_sha256: Annotated[str | None, Field(pattern=r"^[a-fA-F0-9]{64}$")] = None
    failure_reason: Annotated[str | None, Field(max_length=1000)] = None

    @field_validator("started_at", "completed_at")
    @classmethod
    def timestamps_must_be_timezone_aware(cls, value: datetime | None) -> datetime | None:
        if value is not None and (value.tzinfo is None or value.utcoffset() is None):
            raise ValueError("Extraction timestamps must include a timezone")
        return value

    @model_validator(mode="after")
    def validate_run_state(self) -> "ExtractionRun":
        if self.completed_at and self.completed_at < self.started_at:
            raise ValueError("completed_at cannot precede started_at")
        if self.status is ExtractionStatus.COMPLETED and self.completed_at is None:
            raise ValueError("completed extraction requires completed_at")
        if self.status is ExtractionStatus.FAILED and not self.failure_reason:
            raise ValueError("failed extraction requires failure_reason")
        if self.status is ExtractionStatus.RUNNING and self.completed_at is not None:
            raise ValueError("running extraction cannot have completed_at")
        return self
