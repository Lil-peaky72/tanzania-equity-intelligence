-- Additive live-ingestion, raw-response and operational status support.
-- Existing market observations and RLS policies remain unchanged.

create table if not exists public.tei_market_data_ingestion_runs (
  id uuid primary key,
  source_id uuid not null references public.tei_market_data_sources(id),
  mode text not null check (mode in ('scheduled','manual','backfill')),
  status text not null check (status in ('running','succeeded','failed','partial')),
  started_at timestamptz not null,
  completed_at timestamptz,
  requested_from date,
  requested_to date,
  instrument_code text,
  retry_count integer not null default 0 check (retry_count >= 0),
  accepted_count integer not null default 0 check (accepted_count >= 0),
  duplicate_count integer not null default 0 check (duplicate_count >= 0),
  conflict_count integer not null default 0 check (conflict_count >= 0),
  quarantined_count integer not null default 0 check (quarantined_count >= 0),
  request_reference text,
  failure_reason text,
  check (completed_at is null or completed_at >= started_at)
);

create table if not exists public.tei_market_data_raw_responses (
  id uuid primary key,
  run_id uuid not null references public.tei_market_data_ingestion_runs(id) on delete cascade,
  content_type text not null,
  payload jsonb not null,
  content_sha256 text not null check (content_sha256 ~ '^[a-f0-9]{64}$'),
  captured_at timestamptz not null,
  unique(run_id, content_sha256)
);

create table if not exists public.tei_market_data_conflicts (
  id uuid primary key,
  run_id uuid not null references public.tei_market_data_ingestion_runs(id) on delete cascade,
  source_id uuid not null references public.tei_market_data_sources(id),
  series_type text not null check (series_type in (
    'equity_daily_bar','index_daily_level','equity_market_cap','market_daily_summary'
  )),
  instrument_code text,
  trade_date date not null,
  existing_sha256 text not null,
  incoming_sha256 text not null,
  existing_values jsonb not null,
  incoming_values jsonb not null,
  resolution text not null default 'unresolved'
    check (resolution in ('unresolved','accepted_correction','preserved_source')),
  detected_at timestamptz not null,
  unique(run_id, source_id, series_type, instrument_code, trade_date)
);

create table if not exists public.tei_market_data_quotes (
  id uuid primary key,
  source_id uuid not null references public.tei_market_data_sources(id),
  instrument_code text not null,
  quoted_at timestamptz not null,
  trade_date date,
  open_price numeric,
  high_price numeric,
  low_price numeric,
  close_price numeric,
  previous_close numeric,
  last_price numeric,
  percentage_change numeric,
  volume numeric,
  turnover numeric,
  deal_count integer,
  currency_code char(3) not null,
  source_record_reference text not null,
  captured_at timestamptz not null,
  data_kind text not null default 'latest_available'
    check (data_kind in ('delayed','latest_available','real_time')),
  check (
    (open_price is null or open_price >= 0)
    and (high_price is null or high_price >= 0)
    and (low_price is null or low_price >= 0)
    and (close_price is null or close_price >= 0)
    and (previous_close is null or previous_close >= 0)
    and (last_price is null or last_price >= 0)
    and (volume is null or volume >= 0)
    and (turnover is null or turnover >= 0)
    and (deal_count is null or deal_count >= 0)
  ),
  unique(source_id, instrument_code)
);

create table if not exists public.tei_market_data_corporate_actions (
  id uuid primary key,
  source_id uuid not null references public.tei_market_data_sources(id),
  instrument_code text not null,
  action_type text not null check (action_type in (
    'dividend','stock_split','reverse_split','rights_issue','bonus_issue','merger','other'
  )),
  ex_date date not null,
  effective_date date,
  ratio text,
  cash_amount numeric,
  currency_code char(3),
  source_record_reference text not null,
  captured_at timestamptz not null,
  adjustment_lineage jsonb not null default '{}'::jsonb,
  unique(source_id, instrument_code, action_type, ex_date, source_record_reference)
);

create index if not exists tei_market_ingestion_source_started_idx
  on public.tei_market_data_ingestion_runs(source_id, started_at desc);
create index if not exists tei_market_conflicts_run_idx
  on public.tei_market_data_conflicts(run_id, detected_at desc);
create index if not exists tei_market_quotes_code_idx
  on public.tei_market_data_quotes(instrument_code);
create index if not exists tei_market_actions_instrument_date_idx
  on public.tei_market_data_corporate_actions(instrument_code, ex_date desc);

alter table public.tei_market_data_ingestion_runs enable row level security;
alter table public.tei_market_data_raw_responses enable row level security;
alter table public.tei_market_data_conflicts enable row level security;
alter table public.tei_market_data_quotes enable row level security;
alter table public.tei_market_data_corporate_actions enable row level security;

revoke all on public.tei_market_data_ingestion_runs,
  public.tei_market_data_raw_responses,
  public.tei_market_data_conflicts,
  public.tei_market_data_quotes,
  public.tei_market_data_corporate_actions
  from anon, authenticated;

create or replace view public.tei_analytics_market_data_quotes
with (security_invoker = true) as
select q.id,q.instrument_code,q.quoted_at,q.trade_date,q.open_price,q.high_price,
       q.low_price,q.close_price,q.previous_close,q.last_price,q.percentage_change,
       q.volume,q.turnover,q.deal_count,q.currency_code,q.source_record_reference,
       q.captured_at,q.data_kind,s.source_code
from public.tei_market_data_quotes q
join public.tei_market_data_sources s on s.id=q.source_id
where s.rights_status='permitted' and 'analytics'=any(s.permitted_uses);
