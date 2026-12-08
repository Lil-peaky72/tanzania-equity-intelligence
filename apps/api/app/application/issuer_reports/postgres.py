"""PostgreSQL adapter for the issuer-report workflow.

Uses one connection/transaction for each application command. The connection
is scoped to the current request context, not shared across concurrent requests.
"""
from __future__ import annotations

import contextvars
import os
from contextlib import contextmanager
from typing import Iterator
from uuid import UUID

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from app.domains.governance.evidence import EvidenceArtifact, ExtractionRun
from app.domains.governance.issuer_report import IssuerReport
from app.domains.governance.models import ObservationCandidate, SourceReference
from .models import AuditEvent


class PostgresWorkflowStore:
    def __init__(self, database_url: str | None = None) -> None:
        self._database_url = database_url or os.getenv("TEI_DATABASE_URL", "")
        if not self._database_url:
            raise RuntimeError("TEI_DATABASE_URL is required for durable issuer workflow storage.")
        self._connection: contextvars.ContextVar[psycopg.Connection | None] = contextvars.ContextVar(
            "tei_issuer_workflow_connection", default=None
        )

    def _execute(self, query: str, params: tuple = (), *, returning: bool = False):
        active = self._connection.get()
        if active is not None:
            cursor = active.execute(query, params)
            return cursor.fetchone() if returning else None
        with psycopg.connect(self._database_url, row_factory=dict_row) as conn:
            cursor = conn.execute(query, params)
            return cursor.fetchone() if returning else None

    @contextmanager
    def transaction(self) -> Iterator[None]:
        if self._connection.get() is not None:
            raise RuntimeError("Nested issuer workflow transactions are not supported.")
        with psycopg.connect(self._database_url, row_factory=dict_row) as conn:
            token = self._connection.set(conn)
            try:
                with conn.transaction():
                    yield
            finally:
                self._connection.reset(token)

    def add_report(self, report: IssuerReport) -> None:
        self._execute(
            """insert into public.tei_issuer_reports
            (id,issuer_code,title,period_type,period_start,period_end,consolidation_scope,
             reporting_currency,registered_by,registered_at)
            values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (report.id,report.issuer_code,report.title,report.period_type.value,
             report.period_start,report.period_end,report.consolidation_scope.value,
             report.reporting_currency,report.registered_by,report.registered_at),
        )

    def get_report(self, report_id: UUID) -> IssuerReport | None:
        row = self._execute("select id,issuer_code,title,period_type,period_start,period_end,consolidation_scope,reporting_currency,registered_by::text as registered_by,registered_at from public.tei_issuer_reports where id=%s",(report_id,),returning=True)
        return IssuerReport.model_validate(row) if row else None

    def add_evidence(self, report_id: UUID, artifact: EvidenceArtifact) -> None:
        self._execute(
            """insert into public.tei_evidence_artifacts
            (id,report_id,source_name,title,media_type,byte_size,sha256,private_storage_key,
             source_url,published_at,retrieved_at,rights_status,rights_notes)
            values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (artifact.id,report_id,artifact.source_name,artifact.title,artifact.media_type,
             artifact.byte_size,artifact.sha256,artifact.private_storage_key,
             str(artifact.source_url) if artifact.source_url else None,artifact.published_at,
             artifact.retrieved_at,artifact.rights_status.value,artifact.rights_notes),
        )

    def _evidence(self, row) -> EvidenceArtifact:
        return EvidenceArtifact.model_validate(row)

    def get_evidence(self, artifact_id: UUID) -> EvidenceArtifact | None:
        row=self._execute("select id,source_name,title,media_type,byte_size,sha256,private_storage_key,source_url,published_at,retrieved_at,rights_status,rights_notes from public.tei_evidence_artifacts where id=%s",(artifact_id,),returning=True)
        return self._evidence(row) if row else None

    def get_evidence_report_id(self, artifact_id: UUID) -> UUID | None:
        row=self._execute("select report_id from public.tei_evidence_artifacts where id=%s",(artifact_id,),returning=True)
        return row["report_id"] if row else None

    def list_evidence(self, report_id: UUID) -> tuple[EvidenceArtifact,...]:
        active=self._connection.get()
        if active is not None:
            rows=active.execute("select id,source_name,title,media_type,byte_size,sha256,private_storage_key,source_url,published_at,retrieved_at,rights_status,rights_notes from public.tei_evidence_artifacts where report_id=%s order by retrieved_at,id",(report_id,)).fetchall()
        else:
            with psycopg.connect(self._database_url,row_factory=dict_row) as conn:
                rows=conn.execute("select * from public.tei_evidence_artifacts where report_id=%s order by retrieved_at,id",(report_id,)).fetchall()
        return tuple(self._evidence(row) for row in rows)

    def find_evidence_by_sha256(self, report_id: UUID, sha256: str) -> EvidenceArtifact | None:
        row=self._execute("select id,source_name,title,media_type,byte_size,sha256,private_storage_key,source_url,published_at,retrieved_at,rights_status,rights_notes from public.tei_evidence_artifacts where report_id=%s and lower(sha256)=lower(%s)",(report_id,sha256),returning=True)
        return self._evidence(row) if row else None

    def add_extraction_run(self, run: ExtractionRun) -> None:
        self._execute(
            """insert into public.tei_extraction_runs
            (id,evidence_artifact_id,method,extractor_name,extractor_version,initiated_by,
             started_at,completed_at,status,output_sha256,failure_reason)
            values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (run.id,run.evidence_artifact_id,run.method.value,run.extractor_name,
             run.extractor_version,run.initiated_by,run.started_at,run.completed_at,
             run.status.value,run.output_sha256,run.failure_reason),
        )

    def get_extraction_run(self, run_id: UUID) -> ExtractionRun | None:
        row=self._execute("select id,evidence_artifact_id,method,extractor_name,extractor_version,initiated_by::text as initiated_by,started_at,completed_at,status,output_sha256,failure_reason from public.tei_extraction_runs where id=%s",(run_id,),returning=True)
        return ExtractionRun.model_validate(row) if row else None

    def list_extraction_runs(self, report_id: UUID) -> tuple[ExtractionRun,...]:
        active=self._connection.get()
        sql="""select x.id,x.evidence_artifact_id,x.method,x.extractor_name,x.extractor_version,x.initiated_by::text as initiated_by,x.started_at,x.completed_at,x.status,x.output_sha256,x.failure_reason from public.tei_extraction_runs x
        join public.tei_evidence_artifacts e on e.id=x.evidence_artifact_id
        where e.report_id=%s order by x.started_at,x.id"""
        if active is not None:
            rows=active.execute(sql,(report_id,)).fetchall()
        else:
            with psycopg.connect(self._database_url,row_factory=dict_row) as conn:
                rows=conn.execute(sql,(report_id,)).fetchall()
        return tuple(ExtractionRun.model_validate(row) for row in rows)

    def add_candidate(self, candidate: ObservationCandidate) -> None:
        src=candidate.source
        self._execute(
            """insert into public.tei_observation_candidates
            (id,extraction_run_id,concept_code,issuer_code,period_start,period_end,numeric_value,
             missing_reason,currency_code,unit,scale,reported_label,source_locator,submitted_by,submitted_at)
            values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (candidate.id,candidate.extraction_run_id,candidate.concept_code,candidate.issuer_code,
             candidate.period_start,candidate.period_end,candidate.value,candidate.missing_reason,
             candidate.currency_code,candidate.unit,candidate.scale,candidate.reported_label,
             src.locator,candidate.submitted_by,candidate.submitted_at),
        )

    def list_candidates(self, report_id: UUID) -> tuple[ObservationCandidate,...]:
        sql="""select c.id,c.extraction_run_id,c.concept_code,c.issuer_code,c.period_start,c.period_end,c.numeric_value,c.missing_reason,c.currency_code,c.unit,c.scale,c.reported_label,c.source_locator,c.submitted_by::text as submitted_by,c.submitted_at,e.id as ev_id,e.source_name,e.source_url,e.title as document_title,
        e.published_at,e.retrieved_at,e.sha256
        from public.tei_observation_candidates c
        join public.tei_extraction_runs x on x.id=c.extraction_run_id
        join public.tei_evidence_artifacts e on e.id=x.evidence_artifact_id
        where e.report_id=%s order by c.concept_code,c.period_end,c.id"""
        active=self._connection.get()
        if active is not None:
            rows=active.execute(sql,(report_id,)).fetchall()
        else:
            with psycopg.connect(self._database_url,row_factory=dict_row) as conn:
                rows=conn.execute(sql,(report_id,)).fetchall()
        result=[]
        for row in rows:
            source=SourceReference(
                source_name=row["source_name"],source_url=row["source_url"],
                evidence_artifact_id=row["ev_id"],document_title=row["document_title"],
                publication_date=row["published_at"].date() if row["published_at"] else None,
                retrieved_at=row["retrieved_at"],locator=row["source_locator"],
                document_sha256=row["sha256"],
            )
            result.append(ObservationCandidate(
                id=row["id"],concept_code=row["concept_code"],issuer_code=row["issuer_code"],
                period_start=row["period_start"],period_end=row["period_end"],
                value=row["numeric_value"],missing_reason=row["missing_reason"],
                currency_code=row["currency_code"],unit=row["unit"],scale=row["scale"],
                reported_label=row["reported_label"],source=source,submitted_by=row["submitted_by"],
                submitted_at=row["submitted_at"],extraction_run_id=row["extraction_run_id"],
            ))
        return tuple(result)

    def append_audit_event(self, event: AuditEvent) -> None:
        self._execute(
            """insert into public.tei_workflow_audit_events
            (id,entity_type,entity_id,event_type,actor_id,actor_roles,occurred_at,correlation_id,references_json)
            values (%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (event.id,event.entity_type,event.entity_id,event.event_type,event.actor_id,
             list(event.actor_roles),event.occurred_at,event.correlation_id,Jsonb(event.references)),
        )

    def list_audit_events(self, entity_id: UUID) -> tuple[AuditEvent,...]:
        active=self._connection.get()
        sql="select * from public.tei_workflow_audit_events where entity_id=%s order by occurred_at,id"
        if active is not None:
            rows=active.execute(sql,(entity_id,)).fetchall()
        else:
            with psycopg.connect(self._database_url,row_factory=dict_row) as conn:
                rows=conn.execute(sql,(entity_id,)).fetchall()
        return tuple(AuditEvent(
            id=row["id"],entity_type=row["entity_type"],entity_id=row["entity_id"],
            event_type=row["event_type"],actor_id=str(row["actor_id"]),
            actor_roles=tuple(row["actor_roles"]),occurred_at=row["occurred_at"],
            correlation_id=row["correlation_id"],references=row["references_json"],
        ) for row in rows)
