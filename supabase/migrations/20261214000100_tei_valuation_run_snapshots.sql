-- Persist immutable, reproducible snapshots for approved-observation DCF runs.
create table if not exists public.tei_valuation_runs (
  id uuid primary key,
  report_id uuid not null references public.tei_issuer_reports(id) on delete restrict,
  calculated_by uuid not null references auth.users(id) on delete restrict,
  calculated_at timestamptz not null,
  calculation text not null,
  method_version text not null,
  valuation_date date not null,
  currency_code char(3) not null check (currency_code ~ '^[A-Z]{3}$'),
  input_snapshot text not null,
  result_snapshot text not null,
  source_observations jsonb not null,
  input_sha256 char(64) not null check (input_sha256 ~ '^[a-f0-9]{64}$'),
  result_sha256 char(64) not null check (result_sha256 ~ '^[a-f0-9]{64}$'),
  created_at timestamptz not null default now(),
  check (length(trim(calculation)) > 0),
  check (length(trim(method_version)) > 0),
  check (jsonb_typeof(input_snapshot::jsonb) = 'object'),
  check (jsonb_typeof(result_snapshot::jsonb) = 'object'),
  check (jsonb_typeof(source_observations) = 'array')
);

create index if not exists tei_valuation_runs_report_created_idx
  on public.tei_valuation_runs(report_id, calculated_at desc, id desc);

alter table public.tei_valuation_runs enable row level security;
create policy tei_valuation_runs_read on public.tei_valuation_runs
  for select to authenticated
  using (
    exists (
      select 1 from public.tei_issuer_reports r
      where r.id = report_id
        and public.tei_has_role(
          array['analyst','validator','reviewer','data_admin','reader'],
          r.issuer_code
        )
    )
  );
revoke all on public.tei_valuation_runs from anon, authenticated;
grant select on public.tei_valuation_runs to authenticated;

create or replace function public.tei_valuation_runs_reject_mutation()
returns trigger language plpgsql set search_path = '' as $$
begin
  raise exception 'Valuation runs are immutable; create a new run instead';
end;
$$;
drop trigger if exists tei_valuation_runs_immutable on public.tei_valuation_runs;
create trigger tei_valuation_runs_immutable
  before update or delete on public.tei_valuation_runs
  for each row execute function public.tei_valuation_runs_reject_mutation();
