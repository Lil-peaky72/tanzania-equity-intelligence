from datetime import UTC, date, datetime
from uuid import uuid4

from app.application.issuer_reports.context import ActorContext, Role
from app.application.issuer_reports.in_memory import InMemoryEvidenceObjectStore, InMemoryWorkflowStore
from app.application.issuer_reports.models import RegisterReportCommand
from app.application.issuer_reports.services import IssuerReportService
from app.domains.governance.issuer_report import ReportPeriodType


def test_report_listing_is_scoped_to_actor_issuer_grants():
    store = InMemoryWorkflowStore()
    service = IssuerReportService(
        store, InMemoryEvidenceObjectStore(),
        clock=lambda: datetime(2026, 12, 8, tzinfo=UTC),
    )
    global_analyst = ActorContext(
        actor_id=str(uuid4()), roles=frozenset({Role.ANALYST}), correlation_id="seed",
    )
    for issuer in ("TBL", "NMB", "CRDB"):
        service.register_report(global_analyst, RegisterReportCommand(
            issuer_code=issuer, title=f"{issuer} annual report",
            period_type=ReportPeriodType.ANNUAL,
            period_start=date(2025, 1, 1), period_end=date(2025, 12, 31),
            reporting_currency="TZS",
        ))

    scoped_analyst = ActorContext(
        actor_id=str(uuid4()), roles=frozenset(), correlation_id="scoped",
        issuer_roles=(("TBL", Role.ANALYST),),
    )
    visible = service.list_reports(scoped_analyst)
    assert [report.issuer_code for report in visible] == ["TBL"]


def test_report_listing_returns_empty_for_actor_without_workspace_role():
    store = InMemoryWorkflowStore()
    service = IssuerReportService(store, InMemoryEvidenceObjectStore())
    actor = ActorContext(actor_id=str(uuid4()), roles=frozenset(), correlation_id="none")
    assert service.list_reports(actor) == ()
