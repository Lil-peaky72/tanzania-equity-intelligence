-- Explicit, auditable evidence-retention controls.
-- No default retention duration is imposed and no evidence is purged by this migration.
create table if not exists public.tei_evidence_retention_policies (
  policy_code text primary key,
  policy_version text not null,
  retention_days integer not null check (retention_days > 0),
  policy_description text not null,
  approved_by uuid not null references auth.users(id) on delete restrict,
  approved_at timestamptz not null,
  active boolean not null default true,
  created_at timestamptz not null default now(),
  check (approved_at <= created_at)
);

alter table public.tei_evidence_artifacts
  add column if not exists retention_policy_code text
    references public.tei_evidence_retention_policies(policy_code) on delete restrict,
  add column if not exists retention_expires_at timestamptz,
  add column if not exists legal_hold_at timestamptz,
  add column if not exists purged_at timestamptz,
  add column if not exists purge_reason text;

alter table public.tei_evidence_artifacts
  drop constraint if exists tei_evidence_retention_pair_check;
alter table public.tei_evidence_artifacts
  add constraint tei_evidence_retention_pair_check
  check (
    (retention_policy_code is null and retention_expires_at is null)
    or
    (retention_policy_code is not null and retention_expires_at is not null)
  );

alter table public.tei_evidence_artifacts
  drop constraint if exists tei_evidence_purge_state_check;
alter table public.tei_evidence_artifacts
  add constraint tei_evidence_purge_state_check
  check (
    (purged_at is null and purge_reason is null)
    or
    (purged_at is not null and legal_hold_at is null
      and retention_expires_at is not null
      and retention_expires_at <= purged_at
      and nullif(trim(purge_reason), '') is not null)
  );

create index if not exists tei_evidence_retention_due_idx
  on public.tei_evidence_artifacts(retention_expires_at, id)
  where purged_at is null and legal_hold_at is null
    and retention_expires_at is not null;

create table if not exists public.tei_evidence_retention_events (
  id uuid primary key default gen_random_uuid(),
  evidence_artifact_id uuid not null
    references public.tei_evidence_artifacts(id) on delete restrict,
  decision text not null check (
    decision in ('policy_assigned','hold_applied','hold_released',
                 'purge_scheduled','purge_cancelled','object_purged')
  ),
  policy_code text references public.tei_evidence_retention_policies(policy_code) on delete restrict,
  reason text not null check (length(trim(reason)) >= 10),
  actor_id uuid not null references auth.users(id) on delete restrict,
  occurred_at timestamptz not null default now(),
  correlation_id text not null
);

create or replace function public.tei_reject_retention_event_mutation()
returns trigger language plpgsql set search_path = '' as $$
begin
  raise exception 'TEI evidence-retention history is append-only';
end;
$$;

drop trigger if exists tei_evidence_retention_events_immutable
  on public.tei_evidence_retention_events;
create trigger tei_evidence_retention_events_immutable
  before update or delete on public.tei_evidence_retention_events
  for each row execute function public.tei_reject_retention_event_mutation();

alter table public.tei_evidence_retention_policies enable row level security;
alter table public.tei_evidence_retention_events enable row level security;
revoke all on public.tei_evidence_retention_policies,
  public.tei_evidence_retention_events from anon, authenticated;
revoke all on public.tei_evidence_artifacts from anon, authenticated;

comment on column public.tei_evidence_artifacts.retention_expires_at is
  'Explicit expiry set only after an approved retention policy is assigned; null means no purge eligibility.';
comment on column public.tei_evidence_artifacts.legal_hold_at is
  'Non-null blocks purge regardless of expiry. Release requires a separately audited retention event.';
comment on column public.tei_evidence_artifacts.purged_at is
  'Set only after private object deletion is confirmed; this migration does not perform deletion.';
