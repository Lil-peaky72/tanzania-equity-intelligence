from contextlib import contextmanager
from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.issuer_auth import authenticated_issuer_actor
from app.api.issuer_reports import get_workflow_service, router
from app.application.issuer_reports.context import ActorContext, Role
from app.application.issuer_reports.models import ValuationRunSnapshot
from app.application.issuer_reports.valuation import (
    ApprovedObservationDCFRequest,
    ApprovedObservationValuationError,
    calculate_dcf_from_approved_observations,
)
from app.domains.governance.issuer_report import (
    ConsolidationScope,
    IssuerReport,
    ReportPeriodType,
)

D = Decimal
PERIOD_START = date(2025, 1, 1)
PERIOD_END = date(2025, 12, 31)


def _report() -> IssuerReport:
    return IssuerReport(
        id=uuid4(),
        issuer_code="TBL",
        title="TBL annual report 2025",
        period_type=ReportPeriodType.ANNUAL,
        period_start=PERIOD_START,
        period_end=PERIOD_END,
        consolidation_scope=ConsolidationScope.CONSOLIDATED,
        reporting_currency="TZS",
        registered_by="analyst-1",
        registered_at=datetime(2026, 3, 1, tzinfo=UTC),
    )


def _observation(
    concept_code: str,
    value: str,
    *,
    unit: str = "TZS",
    scale: str = "millions",
    currency_code: str | None = "TZS",
    period_start: date = PERIOD_START,
    period_end: date = PERIOD_END,
) -> dict:
    return {
        "candidate_id": str(uuid4()),
        "issuer_code": "TBL",
        "concept_code": concept_code,
        "period_start": period_start,
        "period_end": period_end,
        "value": D(value),
        "missing_reason": None,
        "currency_code": currency_code,
        "unit": unit,
        "scale": scale,
        "reported_label": concept_code,
        "revision_id": str(uuid4()),
        "validation_report_id": str(uuid4()),
        "approved_by": "reviewer-1",
        "decided_at": datetime(2026, 4, 1, tzinfo=UTC),
        "source_name": "Synthetic test source",
        "source_title": "Synthetic TBL report",
        "source_url": "https://example.test/report.pdf",
        "source_sha256": "a" * 64,
        "source_locator": "Page 10, Note 4",
        "rights_status": "unassessed",
    }


def _request(**overrides) -> ApprovedObservationDCFRequest:
    values = {
        "period_start": PERIOD_START,
        "period_end": PERIOD_END,
        "valuation_date": date(2026, 12, 8),
        "currency_code": "TZS",
        "monetary_unit": "TZS",
        "share_unit": "shares",
        "free_cash_flow_concept_code": "FCF",
        "net_debt_concept_code": "NET_DEBT",
        "diluted_shares_concept_code": "DILUTED_SHARES",
        "forecast_growth_rates": (D("0.10"), D("0.08"), D("0.06")),
        "wacc": D("0.12"),
        "terminal_growth_rate": D("0.03"),
    }
    values.update(overrides)
    return ApprovedObservationDCFRequest(**values)


def _observations() -> list[dict]:
    return [
        _observation("FCF", "100"),
        _observation("NET_DEBT", "20"),
        _observation("DILUTED_SHARES", "100", unit="shares"),
    ]


def test_dcf_uses_explicitly_mapped_approved_values_and_scale_factors():
    result = calculate_dcf_from_approved_observations(
        report=_report(),
        observations=_observations(),
        request=_request(),
    )

    assert result.calculation == "approved_observation_fcff_dcf"
    assert result.result.periods[0].free_cash_flow == D("110000000.00")
    assert result.result.net_debt == D("20000000")
    assert result.result.diluted_shares == D("100000000")
    assert result.result.other_claims == D("0")
    assert result.result.non_operating_assets == D("0")
    assert len(result.source_observations) == 3
    assert len(result.provenance.input_sha256) == 64
    assert len(result.provenance.result_sha256) == 64
    assert result.source_observations[0]["source_sha256"] == "a" * 64


def test_dcf_rejects_unapproved_or_missing_concept_mapping():
    observations = _observations()[:2]
    with pytest.raises(ApprovedObservationValuationError, match="No approved observation"):
        calculate_dcf_from_approved_observations(
            report=_report(), observations=observations, request=_request()
        )


@pytest.mark.parametrize(
    "override, message",
    [
        ({"currency_code": "USD"}, "valuation currency"),
        ({"period_start": date(2024, 1, 1)}, "exactly match"),
        ({"valuation_date": date(2025, 12, 30)}, "cannot precede"),
    ],
)
def test_dcf_rejects_report_context_mismatch(override, message):
    with pytest.raises(ApprovedObservationValuationError, match=message):
        calculate_dcf_from_approved_observations(
            report=_report(), observations=_observations(), request=_request(**override)
        )


def test_dcf_rejects_mismatched_observation_currency_or_unit():
    rows = _observations()
    rows[0] = _observation("FCF", "100", currency_code="USD")
    with pytest.raises(ApprovedObservationValuationError, match="mismatched currency"):
        calculate_dcf_from_approved_observations(
            report=_report(), observations=rows, request=_request()
        )

    rows = _observations()
    rows[1] = _observation("NET_DEBT", "20", unit="USD")
    with pytest.raises(ApprovedObservationValuationError, match="monetary unit"):
        calculate_dcf_from_approved_observations(
            report=_report(), observations=rows, request=_request()
        )


def test_dcf_rejects_unknown_scale_and_ambiguous_duplicate_facts():
    rows = _observations()
    rows[0] = _observation("FCF", "100", scale="crores")
    with pytest.raises(ApprovedObservationValuationError, match="Unsupported scale"):
        calculate_dcf_from_approved_observations(
            report=_report(), observations=rows, request=_request()
        )

    rows = _observations()
    rows.append(_observation("FCF", "101"))
    with pytest.raises(ApprovedObservationValuationError, match="multiple approved"):
        calculate_dcf_from_approved_observations(
            report=_report(), observations=rows, request=_request()
        )


def test_dcf_requires_positive_base_fcf_and_finite_growth_assumptions():
    rows = _observations()
    rows[0] = _observation("FCF", "-10")
    with pytest.raises(ApprovedObservationValuationError, match="must be positive"):
        calculate_dcf_from_approved_observations(
            report=_report(), observations=rows, request=_request()
        )


class _Store:
    def __init__(self, report, observations):
        self.report = report
        self.observations = observations
        self.audit_events = []
        self.valuation_runs = []

    def get_report(self, report_id):
        return self.report if report_id == self.report.id else None

    def list_approved_observations(self, report_id):
        return self.observations if report_id == self.report.id else ()

    def lock_candidate(self, candidate_id):
        assert any(item["candidate_id"] == str(candidate_id) for item in self.observations)

    @contextmanager
    def transaction(self):
        yield

    def append_audit_event(self, event):
        self.audit_events.append(event)

    def add_valuation_run(self, snapshot):
        self.valuation_runs.append(snapshot)

    def list_valuation_runs(self, report_id):
        return tuple(run for run in self.valuation_runs if run.report_id == report_id)


class _Service:
    def __init__(self, store):
        self.workflow_store = store


def test_authenticated_api_calculates_and_audits_approved_observation_dcf():
    report = _report()
    store = _Store(report, _observations())
    service = _Service(store)
    actor = ActorContext(
        actor_id=str(uuid4()),
        roles=frozenset({Role.ANALYST}),
        correlation_id="dcf-bridge-test",
    )
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[authenticated_issuer_actor] = lambda: actor
    app.dependency_overrides[get_workflow_service] = lambda: service
    client = TestClient(app)

    payload = _request().model_dump(mode="json")
    response = client.post(
        f"/api/v1/issuer-reports/{report.id}/valuations/dcf",
        json=payload,
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["calculation"] == "approved_observation_fcff_dcf"
    assert body["currency_code"] == "TZS"
    assert body["result"]["value_per_share"]
    assert len(body["provenance"]["input_sha256"]) == 64
    assert len(store.audit_events) == 1
    assert store.audit_events[0].event_type == "valuation.calculated"
    assert store.audit_events[0].references["report_id"] == str(report.id)
    assert len(store.valuation_runs) == 1
    assert str(store.valuation_runs[0].id) == body["valuation_run_id"]
    assert store.valuation_runs[0].input_snapshot
    assert store.valuation_runs[0].result_snapshot
    assert store.valuation_runs[0].source_observations
    assert store.valuation_runs[0].input_sha256 == body["provenance"]["input_sha256"]



def test_authenticated_api_rejects_reader_from_running_valuation():
    report = _report()
    store = _Store(report, _observations())
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[authenticated_issuer_actor] = lambda: ActorContext(
        actor_id="reader-1",
        roles=frozenset({Role.READER}),
        correlation_id="reader-test",
    )
    app.dependency_overrides[get_workflow_service] = lambda: _Service(store)

    response = TestClient(app).post(
        f"/api/v1/issuer-reports/{report.id}/valuations/dcf",
        json=_request().model_dump(mode="json"),
    )

    assert response.status_code == 403
    assert not store.audit_events


def test_authenticated_api_lists_issuer_scoped_valuation_run_history():
    report = _report()
    store = _Store(report, _observations())
    store.valuation_runs.append(ValuationRunSnapshot(
        id=uuid4(),
        report_id=report.id,
        calculated_by=uuid4(),
        calculated_at=datetime(2026, 12, 8, tzinfo=UTC),
        calculation="approved_observation_fcff_dcf",
        method_version="1.0.0",
        valuation_date=date(2026, 12, 8),
        currency_code="TZS",
        input_snapshot='{"inputs":{"wacc":"0.12"}}',
        result_snapshot='{"result":{"value_per_share":"42"}}',
        source_observations=(),
        input_sha256="a" * 64,
        result_sha256="b" * 64,
    ))
    actor = ActorContext(
        actor_id=str(uuid4()),
        roles=frozenset({Role.READER}),
        correlation_id="valuation-history-test",
    )
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[authenticated_issuer_actor] = lambda: actor
    app.dependency_overrides[get_workflow_service] = lambda: _Service(store)

    response = TestClient(app).get(f"/api/v1/issuer-reports/{report.id}/valuations")

    assert response.status_code == 200
    assert response.json()[0]["id"] == str(store.valuation_runs[0].id)
    assert response.json()[0]["input_snapshot"] == store.valuation_runs[0].input_snapshot


def test_postgres_approved_observation_query_excludes_approvals_for_stale_revisions():
    from app.application.issuer_reports.postgres import PostgresWorkflowStore

    class Cursor:
        def fetchall(self):
            return []

    class Connection:
        def __init__(self):
            self.sql = ""

        def execute(self, sql, params):
            self.sql = sql
            assert len(params) == 1
            return Cursor()

    store = PostgresWorkflowStore(database_url="postgresql://test:test@localhost/test")
    connection = Connection()
    token = store._connection.set(connection)
    try:
        assert store.list_approved_observations(uuid4()) == []
    finally:
        store._connection.reset(token)

    assert "latest_revision.revision_number desc" in connection.sql
    assert "d.revision_id is null and not exists" in connection.sql
    assert "d.revision_id is not null and d.revision_id =" in connection.sql
    assert "e.sha256 as source_sha256" in connection.sql


def test_postgres_valuation_run_insert_persists_snapshot_and_lineage():
    from app.application.issuer_reports.postgres import PostgresWorkflowStore

    class Connection:
        def __init__(self):
            self.sql = ""
            self.params = ()

        def execute(self, sql, params):
            self.sql = sql
            self.params = params

    store = PostgresWorkflowStore(database_url="postgresql://test:test@localhost/test")
    connection = Connection()
    token = store._connection.set(connection)
    run_id = uuid4()
    report_id = uuid4()
    actor_id = uuid4()
    observations = [{"candidate_id": str(uuid4()), "value": "12.5"}]
    try:
        store.add_valuation_run(ValuationRunSnapshot(
            id=run_id,
            report_id=report_id,
            calculated_by=actor_id,
            calculated_at=datetime(2026, 12, 8, tzinfo=UTC),
            calculation="approved_observation_fcff_dcf",
            method_version="1.0.0",
            valuation_date=date(2026, 12, 8),
            currency_code="TZS",
            input_snapshot='{"inputs":{"wacc":"0.12"}}',
            result_snapshot='{"result":{"value_per_share":"42"}}',
            source_observations=tuple(observations),
            input_sha256="a" * 64,
            result_sha256="b" * 64,
        ))
    finally:
        store._connection.reset(token)

    assert "insert into public.tei_valuation_runs" in connection.sql
    assert connection.params[:4] == (
        run_id,
        report_id,
        actor_id,
        datetime(2026, 12, 8, tzinfo=UTC),
    )
    assert connection.params[8:10] == (
        '{"inputs":{"wacc":"0.12"}}',
        '{"result":{"value_per_share":"42"}}',
    )
    assert connection.params[10].obj == observations
    assert connection.params[11:] == ("a" * 64, "b" * 64)
