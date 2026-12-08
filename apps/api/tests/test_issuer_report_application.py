import hashlib
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from app.application.issuer_reports import (
    ActorContext,
    AuthorizationError,
    CandidateInput,
    ConflictError,
    InMemoryEvidenceObjectStore,
    InMemoryWorkflowStore,
    InvalidInputError,
    IssuerReportService,
    NotFoundError,
    RecordExtractionRunCommand,
    RegisterEvidenceCommand,
    RegisterReportCommand,
    Role,
)
from app.domains.governance.evidence import (
    ExtractionMethod,
    ExtractionStatus,
    SourceRightsStatus,
)
from app.domains.governance.issuer_report import ConsolidationScope, ReportPeriodType

NOW = datetime(2026, 12, 8, 9, 0, tzinfo=UTC)
PDF = b"%PDF-1.7\nsynthetic test document bytes"


def ctx(actor: str = "analyst-01", *roles: Role) -> ActorContext:
    return ActorContext(
        actor_id=actor,
        roles=frozenset(roles or {Role.ANALYST}),
        correlation_id="req-1",
    )


@pytest.fixture
def store() -> InMemoryWorkflowStore:
    return InMemoryWorkflowStore()


@pytest.fixture
def objects() -> InMemoryEvidenceObjectStore:
    return InMemoryEvidenceObjectStore()


@pytest.fixture
def service(store, objects) -> IssuerReportService:
    return IssuerReportService(store, objects, clock=lambda: NOW)


def report_command(**overrides) -> RegisterReportCommand:
    values = {
        "issuer_code": "TEST",
        "title": "Synthetic annual report 2025",
        "period_type": ReportPeriodType.ANNUAL,
        "period_start": date(2025, 1, 1),
        "period_end": date(2025, 12, 31),
        "reporting_currency": "TZS",
    }
    values.update(overrides)
    return RegisterReportCommand(**values)


def evidence_command(**overrides) -> RegisterEvidenceCommand:
    values = {
        "source_name": "Synthetic issuer",
        "title": "Annual report 2025",
        "media_type": "application/pdf",
        "content": PDF,
        "retrieved_at": NOW - timedelta(days=1),
        "published_at": NOW - timedelta(days=30),
    }
    values.update(overrides)
    return RegisterEvidenceCommand(**values)


def completed_run_command(artifact_id, **overrides) -> RecordExtractionRunCommand:
    values = {
        "evidence_artifact_id": artifact_id,
        "method": ExtractionMethod.MANUAL,
        "extractor_name": "manual-entry",
        "extractor_version": "1",
        "status": ExtractionStatus.COMPLETED,
        "started_at": NOW - timedelta(hours=2),
        "completed_at": NOW - timedelta(hours=1),
    }
    values.update(overrides)
    return RecordExtractionRunCommand(**values)


def candidate_input(**overrides) -> CandidateInput:
    values = {
        "concept_code": "REVENUE",
        "period_start": date(2025, 1, 1),
        "period_end": date(2025, 12, 31),
        "value": Decimal("1000.50"),
        "currency_code": "TZS",
        "unit": "currency",
        "scale": "millions",
        "reported_label": "Revenue",
        "locator": "p. 18, income statement, row 1",
    }
    values.update(overrides)
    return CandidateInput(**values)


def seeded(service):
    report = service.register_report(ctx(), report_command())
    artifact = service.register_evidence(ctx(), report.id, evidence_command())
    run = service.record_extraction_run(ctx(), report.id, completed_run_command(artifact.id))
    return report, artifact, run


# -- report registration ----------------------------------------------------


def test_issuer_scoped_analyst_can_only_register_assigned_issuer(service) -> None:
    scoped = ActorContext(
        actor_id="analyst-tbl", roles=frozenset(), correlation_id="scope-test",
        issuer_roles=(("TBL", Role.ANALYST),),
    )
    report = service.register_report(scoped, report_command(issuer_code="TBL"))
    assert report.issuer_code == "TBL"
    with pytest.raises(AuthorizationError):
        service.register_report(scoped, report_command(issuer_code="NMB"))


def test_report_registration_uses_authenticated_identity_and_server_time(service, store) -> None:
    report = service.register_report(ctx("analyst-07"), report_command())

    assert report.registered_by == "analyst-07"
    assert report.registered_at == NOW
    assert report.consolidation_scope is ConsolidationScope.UNKNOWN
    events = store.list_audit_events(report.id)
    assert [e.event_type for e in events] == ["report.registered"]
    assert events[0].actor_id == "analyst-07"
    assert events[0].correlation_id == "req-1"


def test_commands_cannot_carry_client_asserted_identity() -> None:
    with pytest.raises(ValueError):
        RegisterReportCommand(
            **{
                "issuer_code": "TEST",
                "title": "x",
                "period_type": "annual",
                "period_start": date(2025, 1, 1),
                "period_end": date(2025, 12, 31),
                "reporting_currency": "TZS",
                "registered_by": "someone-else",
            }
        )


@pytest.mark.parametrize("role", [Role.READER, Role.VALIDATOR, Role.REVIEWER, Role.DATA_ADMIN])
def test_only_analysts_can_register_reports(service, role) -> None:
    with pytest.raises(AuthorizationError):
        service.register_report(ctx("u", role), report_command())


def test_report_period_must_be_ordered(service) -> None:
    with pytest.raises(InvalidInputError):
        service.register_report(
            ctx(), report_command(period_start=date(2025, 12, 31), period_end=date(2025, 1, 1))
        )


def test_actor_context_requires_identity_and_correlation_id() -> None:
    with pytest.raises(ValueError):
        ActorContext(actor_id=" ", roles=frozenset({Role.ANALYST}), correlation_id="r")
    with pytest.raises(ValueError):
        ActorContext(actor_id="a", roles=frozenset({Role.ANALYST}), correlation_id="")


# -- evidence ---------------------------------------------------------------


def test_evidence_hash_size_and_rights_are_server_derived(service, objects, store) -> None:
    report = service.register_report(ctx(), report_command())
    summary = service.register_evidence(ctx(), report.id, evidence_command())

    assert summary.sha256 == hashlib.sha256(PDF).hexdigest()
    assert summary.byte_size == len(PDF)
    assert summary.rights_status is SourceRightsStatus.UNASSESSED
    stored = store.get_evidence(summary.id)
    assert objects.has(stored.private_storage_key)
    assert not hasattr(summary, "private_storage_key")
    assert "private_storage_key" not in summary.model_dump()


def test_mismatched_claimed_hash_is_rejected_and_nothing_is_stored(service, objects, store) -> None:
    report = service.register_report(ctx(), report_command())
    with pytest.raises(InvalidInputError):
        service.register_evidence(
            ctx(), report.id, evidence_command(claimed_sha256="0" * 64)
        )
    assert store.list_evidence(report.id) == ()
    assert objects._objects == {}


def test_matching_claimed_hash_is_accepted(service) -> None:
    report = service.register_report(ctx(), report_command())
    summary = service.register_evidence(
        ctx(),
        report.id,
        evidence_command(claimed_sha256=hashlib.sha256(PDF).hexdigest().upper()),
    )
    assert summary.sha256 == hashlib.sha256(PDF).hexdigest()


def test_declared_pdf_must_have_pdf_signature(service) -> None:
    report = service.register_report(ctx(), report_command())
    with pytest.raises(InvalidInputError):
        service.register_evidence(ctx(), report.id, evidence_command(content=b"MZ not a pdf"))


def test_unlisted_media_type_and_empty_and_oversized_content_are_rejected(store, objects) -> None:
    service = IssuerReportService(store, objects, clock=lambda: NOW, max_evidence_bytes=64)
    report = service.register_report(ctx(), report_command())
    with pytest.raises(InvalidInputError):
        service.register_evidence(
            ctx(), report.id, evidence_command(media_type="application/zip", content=b"PK")
        )
    with pytest.raises(InvalidInputError):
        service.register_evidence(ctx(), report.id, evidence_command(content=b""))
    with pytest.raises(InvalidInputError):
        service.register_evidence(
            ctx(), report.id, evidence_command(content=b"%PDF-" + b"x" * 100)
        )


def test_csv_evidence_must_be_utf8(service) -> None:
    report = service.register_report(ctx(), report_command())
    with pytest.raises(InvalidInputError):
        service.register_evidence(
            ctx(),
            report.id,
            evidence_command(media_type="text/csv", content=b"\xff\xfe\x00bad"),
        )
    ok = service.register_evidence(
        ctx(), report.id, evidence_command(media_type="text/csv", content=b"a,b\n1,2\n")
    )
    assert ok.media_type == "text/csv"


def test_duplicate_file_for_same_report_conflicts_without_orphaned_object(
    service, objects
) -> None:
    report = service.register_report(ctx(), report_command())
    service.register_evidence(ctx(), report.id, evidence_command())
    with pytest.raises(ConflictError):
        service.register_evidence(ctx(), report.id, evidence_command())
    assert len(objects._objects) == 1


def test_evidence_retrieval_time_must_be_aware_and_not_future(service) -> None:
    report = service.register_report(ctx(), report_command())
    with pytest.raises(InvalidInputError):
        service.register_evidence(
            ctx(), report.id, evidence_command(retrieved_at=NOW + timedelta(minutes=1))
        )
    with pytest.raises(InvalidInputError):
        service.register_evidence(
            ctx(), report.id, evidence_command(retrieved_at=datetime(2026, 12, 1))
        )


def test_evidence_requires_analyst_and_existing_report(service) -> None:
    report = service.register_report(ctx(), report_command())
    with pytest.raises(AuthorizationError):
        service.register_evidence(ctx("v", Role.VALIDATOR), report.id, evidence_command())
    with pytest.raises(NotFoundError):
        service.register_evidence(ctx(), uuid4(), evidence_command())


# -- extraction runs --------------------------------------------------------


def test_extraction_run_records_authenticated_initiator(service, store) -> None:
    report, artifact, run = seeded(service)
    assert run.initiated_by == "analyst-01"
    assert store.list_extraction_runs(report.id) == (run,)
    assert [e.event_type for e in store.list_audit_events(run.id)] == [
        "extraction_run.recorded"
    ]


def test_running_status_and_bad_run_state_are_rejected(service) -> None:
    report = service.register_report(ctx(), report_command())
    artifact = service.register_evidence(ctx(), report.id, evidence_command())
    with pytest.raises(InvalidInputError):
        service.record_extraction_run(
            ctx(),
            report.id,
            completed_run_command(artifact.id, status=ExtractionStatus.RUNNING, completed_at=None),
        )
    with pytest.raises(InvalidInputError):
        service.record_extraction_run(
            ctx(),
            report.id,
            completed_run_command(artifact.id, status=ExtractionStatus.FAILED, completed_at=NOW),
        )
    with pytest.raises(InvalidInputError):
        service.record_extraction_run(
            ctx(), report.id, completed_run_command(artifact.id, completed_at=NOW + timedelta(days=1))
        )


def test_run_must_reference_evidence_of_the_same_report(service) -> None:
    report_a = service.register_report(ctx(), report_command())
    report_b = service.register_report(ctx(), report_command(issuer_code="OTHER"))
    artifact_b = service.register_evidence(ctx(), report_b.id, evidence_command())
    with pytest.raises(NotFoundError):
        service.record_extraction_run(ctx(), report_a.id, completed_run_command(artifact_b.id))


# -- candidates -------------------------------------------------------------


def test_candidates_inherit_provenance_from_evidence_and_identity_from_actor(
    service, store
) -> None:
    report, artifact, run = seeded(service)
    (candidate,) = service.record_candidates(ctx(), run.id, [candidate_input()])

    assert candidate.issuer_code == "TEST"
    assert candidate.submitted_by == "analyst-01"
    assert candidate.submitted_at == NOW
    assert candidate.extraction_run_id == run.id
    assert candidate.source.evidence_artifact_id == artifact.id
    assert candidate.source.document_sha256 == artifact.sha256
    assert candidate.source.retrieved_at == artifact.retrieved_at
    assert candidate.source.locator == "p. 18, income statement, row 1"
    assert [e.event_type for e in store.list_audit_events(candidate.id)] == [
        "candidate.recorded"
    ]


def test_zero_is_preserved_and_missing_requires_reason(service) -> None:
    report, _, run = seeded(service)
    (zero,) = service.record_candidates(
        ctx(), run.id, [candidate_input(value=Decimal("0"), locator="p. 20")]
    )
    assert zero.value == Decimal("0")
    with pytest.raises(InvalidInputError):
        service.record_candidates(
            ctx(), run.id, [candidate_input(value=None, locator="p. 21")]
        )
    (missing,) = service.record_candidates(
        ctx(),
        run.id,
        [candidate_input(value=None, missing_reason="Not reported", locator="p. 22")],
    )
    assert missing.value is None and missing.missing_reason == "Not reported"


def test_one_invalid_item_rejects_the_whole_candidate_batch(service, store) -> None:
    report, _, run = seeded(service)
    with pytest.raises(InvalidInputError):
        service.record_candidates(
            ctx(),
            run.id,
            [
                candidate_input(locator="p. 1"),
                candidate_input(concept_code="COST_OF_SALES", period_end=date(2026, 12, 31), locator="p. 2"),
            ],
        )
    assert store.list_candidates(report.id) == ()


def test_atomic_rollback_when_conflict_is_detected_after_partial_writes(service, store) -> None:
    report, _, run = seeded(service)
    service.record_candidates(ctx(), run.id, [candidate_input(locator="p. 1")])
    with pytest.raises(ConflictError):
        service.record_candidates(
            ctx(),
            run.id,
            [
                candidate_input(concept_code="COST_OF_SALES", locator="p. 2"),
                candidate_input(locator="p. 1"),
            ],
        )
    assert [c.concept_code for c in store.list_candidates(report.id)] == ["REVENUE"]


def test_duplicate_candidate_within_batch_is_rejected(service) -> None:
    _, _, run = seeded(service)
    with pytest.raises(ConflictError):
        service.record_candidates(ctx(), run.id, [candidate_input(), candidate_input()])


def test_candidate_currency_must_match_report_currency(service) -> None:
    _, _, run = seeded(service)
    with pytest.raises(InvalidInputError):
        service.record_candidates(ctx(), run.id, [candidate_input(currency_code="USD")])


def test_comparative_prior_period_candidates_are_allowed(service) -> None:
    _, _, run = seeded(service)
    (candidate,) = service.record_candidates(
        ctx(),
        run.id,
        [
            candidate_input(
                period_start=date(2024, 1, 1), period_end=date(2024, 12, 31), locator="p. 18 comparative"
            )
        ],
    )
    assert candidate.period_end == date(2024, 12, 31)


def test_failed_run_cannot_receive_candidates(service) -> None:
    report = service.register_report(ctx(), report_command())
    artifact = service.register_evidence(ctx(), report.id, evidence_command())
    failed = service.record_extraction_run(
        ctx(),
        report.id,
        completed_run_command(
            artifact.id,
            status=ExtractionStatus.FAILED,
            failure_reason="Scanned pages unreadable",
        ),
    )
    with pytest.raises(ConflictError):
        service.record_candidates(ctx(), failed.id, [candidate_input()])


def test_candidates_require_analyst_run_and_input(service) -> None:
    _, _, run = seeded(service)
    with pytest.raises(AuthorizationError):
        service.record_candidates(ctx("r", Role.REVIEWER), run.id, [candidate_input()])
    with pytest.raises(NotFoundError):
        service.record_candidates(ctx(), uuid4(), [candidate_input()])
    with pytest.raises(InvalidInputError):
        service.record_candidates(ctx(), run.id, [])


# -- workspace read model ---------------------------------------------------


def test_workspace_status_progresses_and_hides_private_storage_keys(service) -> None:
    report = service.register_report(ctx(), report_command())
    assert service.get_workspace(ctx(), report.id).derived_status == "registered"
    artifact = service.register_evidence(ctx(), report.id, evidence_command())
    assert service.get_workspace(ctx(), report.id).derived_status == "received"
    run = service.record_extraction_run(ctx(), report.id, completed_run_command(artifact.id))
    service.record_candidates(ctx(), run.id, [candidate_input()])

    workspace = service.get_workspace(ctx("rev", Role.REVIEWER), report.id)
    assert workspace.derived_status == "extracted"
    assert workspace.counts == {"evidence": 1, "extraction_runs": 1, "candidates": 1}
    assert "private_storage_key" not in workspace.model_dump_json()


def test_workspace_reports_failed_extraction_and_denies_readers(service) -> None:
    report = service.register_report(ctx(), report_command())
    artifact = service.register_evidence(ctx(), report.id, evidence_command())
    service.record_extraction_run(
        ctx(),
        report.id,
        completed_run_command(
            artifact.id, status=ExtractionStatus.FAILED, failure_reason="Unreadable"
        ),
    )
    assert service.get_workspace(ctx(), report.id).derived_status == "extraction_failed"
    with pytest.raises(AuthorizationError):
        service.get_workspace(ctx("r", Role.READER), report.id)
    with pytest.raises(NotFoundError):
        service.get_workspace(ctx(), uuid4())


def test_candidates_are_never_marked_approved_by_this_workflow(service) -> None:
    _, _, run = seeded(service)
    (candidate,) = service.record_candidates(ctx(), run.id, [candidate_input()])
    assert not hasattr(candidate, "approved_by")
    assert not hasattr(candidate, "status")
