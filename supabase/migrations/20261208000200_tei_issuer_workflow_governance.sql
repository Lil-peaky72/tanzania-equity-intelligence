-- Additive issuer workflow governance schema. Not applied to hosted Supabase.
create table if not exists public.tei_role_assignments (
 id uuid primary key default gen_random_uuid(),
 user_id uuid not null references auth.users(id) on delete restrict,
 role text not null check (role in ('analyst','validator','reviewer','data_admin','reader')),
 issuer_code text, granted_by uuid references auth.users(id) on delete set null,
 granted_at timestamptz not null default now(), revoked_at timestamptz,
 check ((issuer_code is null) or length(trim(issuer_code)) > 0),
 check (revoked_at is null or revoked_at >= granted_at)
);
create index if not exists tei_role_assignments_active_idx on public.tei_role_assignments(user_id,role,issuer_code) where revoked_at is null;
create or replace function public.tei_has_role(required_roles text[], target_issuer text default null)
returns boolean language sql stable security definer set search_path = '' as $$
 select exists (select 1 from public.tei_role_assignments r where r.user_id=(select auth.uid()) and r.revoked_at is null and r.role=any(required_roles) and (r.issuer_code is null or r.issuer_code=target_issuer));
$$;
revoke all on function public.tei_has_role(text[],text) from public,anon;
grant execute on function public.tei_has_role(text[],text) to authenticated;
create table if not exists public.tei_issuer_reports (
 id uuid primary key default gen_random_uuid(), issuer_code text not null, title text not null,
 period_type text not null check(period_type in ('annual','interim','quarter')),
 period_start date not null, period_end date not null,
 consolidation_scope text not null default 'unknown' check(consolidation_scope in ('consolidated','separate','unknown')),
 reporting_currency char(3) not null check(reporting_currency ~ '^[A-Z]{3}$'),
 registered_by uuid not null references auth.users(id) on delete restrict, registered_at timestamptz not null default now(),
 request_key text, row_version integer not null default 1 check(row_version>0),
 check(length(trim(issuer_code)) between 1 and 32), check(period_start<=period_end),
 unique(registered_by,request_key)
);
create index if not exists tei_issuer_reports_issuer_period_idx on public.tei_issuer_reports(issuer_code,period_end desc);
create table if not exists public.tei_evidence_artifacts (
 id uuid primary key default gen_random_uuid(), report_id uuid not null references public.tei_issuer_reports(id) on delete restrict,
 source_name text not null, title text not null, media_type text not null check(media_type in ('application/pdf','text/csv')),
 byte_size bigint not null check(byte_size between 1 and 52428800), sha256 char(64) not null check(sha256 ~ '^[a-f0-9]{64}$'),
 private_storage_key text not null unique, source_url text, published_at timestamptz, retrieved_at timestamptz not null,
 rights_status text not null default 'unassessed' check(rights_status in ('unassessed','internal_only','redistribution_permitted','restricted','prohibited')),
 rights_notes text, created_at timestamptz not null default now(), check(retrieved_at<=created_at), unique(report_id,sha256)
);
create table if not exists public.tei_extraction_runs (
 id uuid primary key default gen_random_uuid(), evidence_artifact_id uuid not null references public.tei_evidence_artifacts(id) on delete restrict,
 method text not null, extractor_name text not null, extractor_version text not null,
 initiated_by uuid not null references auth.users(id) on delete restrict, started_at timestamptz not null, completed_at timestamptz,
 status text not null check(status in ('completed','failed')), output_sha256 char(64), failure_reason text, created_at timestamptz not null default now(),
 check(completed_at is null or completed_at>=started_at), check((status='completed' and completed_at is not null and failure_reason is null) or (status='failed' and failure_reason is not null))
);
create table if not exists public.tei_observation_candidates (
 id uuid primary key default gen_random_uuid(), extraction_run_id uuid not null references public.tei_extraction_runs(id) on delete restrict,
 concept_code text not null, issuer_code text not null, period_start date not null, period_end date not null,
 numeric_value numeric, missing_reason text, currency_code char(3), unit text not null, scale text not null default 'units',
 reported_label text not null, source_locator text not null, submitted_by uuid not null references auth.users(id) on delete restrict,
 submitted_at timestamptz not null default now(), check(period_start<=period_end),
 check((numeric_value is not null and missing_reason is null) or (numeric_value is null and missing_reason is not null)),
 unique(extraction_run_id,concept_code,period_start,period_end,source_locator)
);
create table if not exists public.tei_observation_revisions (
 id uuid primary key default gen_random_uuid(), candidate_id uuid not null references public.tei_observation_candidates(id) on delete restrict,
 revision_number integer not null check(revision_number>0), numeric_value numeric, missing_reason text, reported_label text not null,
 source_locator text not null, reason text not null, created_by uuid not null references auth.users(id) on delete restrict,
 created_at timestamptz not null default now(), check((numeric_value is not null and missing_reason is null) or (numeric_value is null and missing_reason is not null)),
 unique(candidate_id,revision_number)
);
create table if not exists public.tei_candidate_validation_reports (
 id uuid primary key default gen_random_uuid(), candidate_id uuid not null references public.tei_observation_candidates(id) on delete restrict,
 revision_id uuid references public.tei_observation_revisions(id) on delete restrict, ruleset_version text not null,
 result text not null check(result in ('passed','warning','failed')), findings jsonb not null default '[]'::jsonb check(jsonb_typeof(findings)='array'),
 checked_by uuid not null references auth.users(id) on delete restrict, checked_at timestamptz not null default now()
);
create table if not exists public.tei_review_decisions (
 id uuid primary key default gen_random_uuid(), candidate_id uuid not null references public.tei_observation_candidates(id) on delete restrict,
 revision_id uuid references public.tei_observation_revisions(id) on delete restrict,
 validation_report_id uuid not null references public.tei_candidate_validation_reports(id) on delete restrict,
 decision text not null check(decision in ('approved','rejected')), reason text,
 reviewer_id uuid not null references auth.users(id) on delete restrict, decided_at timestamptz not null default now(),
 check(decision<>'rejected' or nullif(trim(reason),'') is not null), unique(candidate_id,revision_id)
);
create table if not exists public.tei_workflow_audit_events (
 id uuid primary key default gen_random_uuid(), entity_type text not null, entity_id uuid not null, event_type text not null,
 actor_id uuid not null references auth.users(id) on delete restrict, actor_roles text[] not null default '{}',
 occurred_at timestamptz not null default now(), correlation_id text not null, references_json jsonb not null default '{}'::jsonb check(jsonb_typeof(references_json)='object')
);
create or replace function public.tei_reject_immutable_mutation() returns trigger language plpgsql set search_path='' as $$ begin raise exception 'TEI governance history is append-only'; end; $$;
do $$ declare t text; begin foreach t in array array['tei_observation_revisions','tei_candidate_validation_reports','tei_review_decisions','tei_workflow_audit_events'] loop
 execute format('drop trigger if exists %I on public.%I',t||'_immutable',t);
 execute format('create trigger %I before update or delete on public.%I for each row execute function public.tei_reject_immutable_mutation()',t||'_immutable',t); end loop; end $$;
alter table public.tei_role_assignments enable row level security;
alter table public.tei_issuer_reports enable row level security;
alter table public.tei_evidence_artifacts enable row level security;
alter table public.tei_extraction_runs enable row level security;
alter table public.tei_observation_candidates enable row level security;
alter table public.tei_observation_revisions enable row level security;
alter table public.tei_candidate_validation_reports enable row level security;
alter table public.tei_review_decisions enable row level security;
alter table public.tei_workflow_audit_events enable row level security;
create policy tei_roles_self_read on public.tei_role_assignments for select to authenticated using(user_id=(select auth.uid()));
create policy tei_reports_read on public.tei_issuer_reports for select to authenticated using(public.tei_has_role(array['analyst','validator','reviewer','data_admin','reader'],issuer_code));
create policy tei_evidence_read on public.tei_evidence_artifacts for select to authenticated using(exists(select 1 from public.tei_issuer_reports r where r.id=report_id and public.tei_has_role(array['analyst','validator','reviewer','data_admin','reader'],r.issuer_code)));
create policy tei_runs_read on public.tei_extraction_runs for select to authenticated using(exists(select 1 from public.tei_evidence_artifacts e join public.tei_issuer_reports r on r.id=e.report_id where e.id=evidence_artifact_id and public.tei_has_role(array['analyst','validator','reviewer','data_admin','reader'],r.issuer_code)));
create policy tei_candidates_read on public.tei_observation_candidates for select to authenticated using(public.tei_has_role(array['analyst','validator','reviewer','data_admin','reader'],issuer_code));
create policy tei_revisions_read on public.tei_observation_revisions for select to authenticated using(exists(select 1 from public.tei_observation_candidates c where c.id=candidate_id and public.tei_has_role(array['analyst','validator','reviewer','data_admin'],c.issuer_code)));
create policy tei_validation_read on public.tei_candidate_validation_reports for select to authenticated using(exists(select 1 from public.tei_observation_candidates c where c.id=candidate_id and public.tei_has_role(array['validator','reviewer','data_admin'],c.issuer_code)));
create policy tei_decisions_read on public.tei_review_decisions for select to authenticated using(exists(select 1 from public.tei_observation_candidates c where c.id=candidate_id and public.tei_has_role(array['analyst','validator','reviewer','data_admin','reader'],c.issuer_code)));
create policy tei_audit_admin_read on public.tei_workflow_audit_events for select to authenticated using(public.tei_has_role(array['data_admin'],null));
revoke all on public.tei_role_assignments,public.tei_issuer_reports,public.tei_evidence_artifacts,public.tei_extraction_runs,public.tei_observation_candidates,public.tei_observation_revisions,public.tei_candidate_validation_reports,public.tei_review_decisions,public.tei_workflow_audit_events from anon,authenticated;
grant select on public.tei_role_assignments,public.tei_issuer_reports,public.tei_evidence_artifacts,public.tei_extraction_runs,public.tei_observation_candidates,public.tei_observation_revisions,public.tei_candidate_validation_reports,public.tei_review_decisions,public.tei_workflow_audit_events to authenticated;