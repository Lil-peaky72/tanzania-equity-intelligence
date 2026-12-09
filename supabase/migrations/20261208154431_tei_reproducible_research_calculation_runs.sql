-- Immutable, owner-scoped snapshots of completed Academic Research Lab calculations.
-- Captures method, inputs, assumptions, results and source lineage for later audit/replay.

create table if not exists public.research_calculation_runs (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null,
  owner_id uuid not null references auth.users(id) on delete cascade,
  calculation_key text not null,
  method_version text not null,
  engine_version text not null,
  input_payload jsonb not null,
  assumptions jsonb not null default '{}'::jsonb,
  result_payload jsonb not null,
  source_references jsonb not null default '[]'::jsonb,
  metadata jsonb not null default '{}'::jsonb,
  input_sha256 char(64) not null,
  result_sha256 char(64) not null,
  idempotency_key text,
  created_at timestamptz not null default now(),
  constraint research_calculation_runs_project_owner_fk
    foreign key (project_id, owner_id)
    references public.research_projects(id, owner_id)
    on delete restrict,
  constraint research_calculation_runs_key_length
    check (char_length(calculation_key) between 1 and 120),
  constraint research_calculation_runs_method_version_length
    check (char_length(method_version) between 1 and 80),
  constraint research_calculation_runs_engine_version_length
    check (char_length(engine_version) between 1 and 80),
  constraint research_calculation_runs_input_object
    check (jsonb_typeof(input_payload) = 'object'),
  constraint research_calculation_runs_assumptions_object
    check (jsonb_typeof(assumptions) = 'object'),
  constraint research_calculation_runs_result_object
    check (jsonb_typeof(result_payload) = 'object'),
  constraint research_calculation_runs_sources_array
    check (jsonb_typeof(source_references) = 'array'),
  constraint research_calculation_runs_metadata_object
    check (jsonb_typeof(metadata) = 'object'),
  constraint research_calculation_runs_input_hash_format
    check (input_sha256 ~ '^[a-f0-9]{64}$'),
  constraint research_calculation_runs_result_hash_format
    check (result_sha256 ~ '^[a-f0-9]{64}$'),
  constraint research_calculation_runs_idempotency_length
    check (idempotency_key is null or char_length(idempotency_key) between 1 and 160),
  constraint research_calculation_runs_idempotency_unique
    unique (owner_id, project_id, idempotency_key)
);

create index if not exists research_calculation_runs_project_created_idx
  on public.research_calculation_runs(project_id, created_at desc);
create index if not exists research_calculation_runs_owner_created_idx
  on public.research_calculation_runs(owner_id, created_at desc);
create index if not exists research_calculation_runs_calculation_created_idx
  on public.research_calculation_runs(calculation_key, created_at desc);

alter table public.research_calculation_runs enable row level security;

create policy research_calculation_runs_select_own
  on public.research_calculation_runs
  for select to authenticated
  using (
    (select auth.uid()) = owner_id
    and exists (
      select 1 from public.research_projects p
      where p.id = project_id and p.owner_id = (select auth.uid())
    )
  );

create policy research_calculation_runs_insert_own
  on public.research_calculation_runs
  for insert to authenticated
  with check (
    (select auth.uid()) = owner_id
    and exists (
      select 1 from public.research_projects p
      where p.id = project_id and p.owner_id = (select auth.uid())
    )
  );

-- Calculation records are immutable. Corrections must be saved as a new run.
create or replace function public.research_calculation_runs_reject_mutation()
returns trigger
language plpgsql
set search_path = ''
as $$
begin
  raise exception 'Research calculation runs are immutable; create a new run instead';
end;
$$;

drop trigger if exists research_calculation_runs_immutable on public.research_calculation_runs;
create trigger research_calculation_runs_immutable
  before update or delete on public.research_calculation_runs
  for each row execute function public.research_calculation_runs_reject_mutation();

revoke all on public.research_calculation_runs from anon, authenticated;
grant select, insert on public.research_calculation_runs to authenticated;
