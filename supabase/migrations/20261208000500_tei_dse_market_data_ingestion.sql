-- DSE market-data ingestion: captured facts are separate from rights-cleared analytics.
-- Additive only; never run against hosted Supabase without explicit deployment approval.
create table if not exists public.tei_market_data_sources (
  id uuid primary key,
  source_code text not null unique check (source_code ~ '^[A-Z][A-Z0-9_.-]{1,39}$'),
  display_name text not null,
  source_type text not null check (source_type in ('exchange','central_bank','issuer','licensed_vendor','manual_research')),
  rights_status text not null default 'unassessed' check (rights_status in ('unassessed','permitted','restricted','prohibited')),
  terms_version text,
  terms_url text,
  rights_reviewed_at timestamptz,
  permitted_uses text[] not null default '{}',
  rights_review_notes text,
  created_at timestamptz not null default now(),
  check (rights_status <> 'permitted' or
    (rights_reviewed_at is not null and terms_version is not null and cardinality(permitted_uses)>0))
);

insert into public.tei_market_data_sources
  (id,source_code,display_name,source_type,rights_status,permitted_uses)
values
  ('d5e0f6b1-2b4f-4e5c-8d30-1c8a9b4e2d10','DSE_OFFICIAL',
   'Dar es Salaam Stock Exchange','exchange','unassessed','{}')
on conflict (source_code) do nothing;

create table if not exists public.tei_market_data_import_batches (
  id uuid primary key,
  source_id uuid not null references public.tei_market_data_sources(id),
  series_type text not null check (series_type in ('equity_daily_bar','index_daily_level')),
  filename text not null,
  content_sha256 text not null check (content_sha256 ~ '^[a-f0-9]{64}$'),
  imported_by text not null,
  imported_at timestamptz not null,
  accepted_count integer not null default 0 check (accepted_count >= 0),
  quarantined_count integer not null default 0 check (quarantined_count >= 0),
  duplicate_count integer not null default 0 check (duplicate_count >= 0),
  status text not null check (status in ('running','completed','failed')),
  failure_reason text,
  unique(source_id, content_sha256)
);

create table if not exists public.tei_equity_daily_bars (
  id uuid primary key,
  batch_id uuid not null references public.tei_market_data_import_batches(id),
  source_id uuid not null references public.tei_market_data_sources(id),
  instrument_code text not null,
  trade_date date not null,
  open_price numeric not null check (open_price >= 0),
  high_price numeric not null check (high_price >= 0),
  low_price numeric not null check (low_price >= 0),
  close_price numeric not null check (close_price >= 0),
  volume numeric not null check (volume >= 0),
  turnover numeric not null check (turnover >= 0),
  deal_count integer not null check (deal_count >= 0),
  currency_code char(3) not null,
  source_record_reference text not null,
  captured_at timestamptz not null,
  adjustment_basis text not null default 'reported_unadjusted'
    check (adjustment_basis in ('reported_unadjusted','adjusted')),
  adjustment_method text,
  unique(source_id, instrument_code, trade_date),
  check (high_price >= greatest(open_price, close_price, low_price)),
  check (low_price <= least(open_price, close_price, high_price)),
  check ((adjustment_basis='adjusted' and adjustment_method is not null)
      or (adjustment_basis='reported_unadjusted' and adjustment_method is null))
);

create table if not exists public.tei_index_daily_levels (
  id uuid primary key,
  batch_id uuid not null references public.tei_market_data_import_batches(id),
  source_id uuid not null references public.tei_market_data_sources(id),
  index_code text not null,
  trade_date date not null,
  close_level numeric not null check (close_level >= 0),
  currency_code char(3) not null,
  source_record_reference text not null,
  captured_at timestamptz not null,
  unique(source_id, index_code, trade_date)
);

create table if not exists public.tei_market_data_quarantine (
  id bigint generated always as identity primary key,
  batch_id uuid not null references public.tei_market_data_import_batches(id),
  row_number integer not null check (row_number >= 2),
  raw_record jsonb not null,
  errors jsonb not null,
  quarantined_at timestamptz not null default now(),
  unique(batch_id, row_number)
);

create index if not exists tei_equity_daily_bars_instrument_date_idx
  on public.tei_equity_daily_bars(instrument_code, trade_date desc);
create index if not exists tei_equity_daily_bars_trade_date_idx
  on public.tei_equity_daily_bars(trade_date desc);
create index if not exists tei_index_daily_levels_code_date_idx
  on public.tei_index_daily_levels(index_code, trade_date desc);
create index if not exists tei_market_import_source_date_idx
  on public.tei_market_data_import_batches(source_id, imported_at desc);

alter table public.tei_market_data_sources enable row level security;
alter table public.tei_market_data_import_batches enable row level security;
alter table public.tei_equity_daily_bars enable row level security;
alter table public.tei_index_daily_levels enable row level security;
alter table public.tei_market_data_quarantine enable row level security;

revoke all on public.tei_market_data_sources, public.tei_market_data_import_batches,
  public.tei_equity_daily_bars, public.tei_index_daily_levels,
  public.tei_market_data_quarantine from anon, authenticated;

-- These views are deliberately rights-gated. Captured rows remain available to
-- restricted internal review through privileged server-side workflows only.
create or replace view public.tei_analytics_equity_daily_bars
with (security_invoker = true) as
select b.id,b.instrument_code,b.trade_date,b.open_price,b.high_price,b.low_price,
       b.close_price,b.volume,b.turnover,b.deal_count,b.currency_code,
       b.source_id,b.source_record_reference,b.captured_at,b.adjustment_basis,
       b.adjustment_method
from public.tei_equity_daily_bars b
join public.tei_market_data_sources s on s.id=b.source_id
where s.rights_status='permitted' and 'analytics' = any(s.permitted_uses);

create or replace view public.tei_analytics_index_daily_levels
with (security_invoker = true) as
select d.id,d.index_code,d.trade_date,d.close_level,d.currency_code,
       d.source_id,d.source_record_reference,d.captured_at
from public.tei_index_daily_levels d
join public.tei_market_data_sources s on s.id=d.source_id
where s.rights_status='permitted' and 'analytics' = any(s.permitted_uses);

comment on table public.tei_equity_daily_bars is
  'Immutable source-reported OHLCV captures; not analytics eligible until source rights permit analytics.';
comment on table public.tei_index_daily_levels is
  'Immutable source-reported index levels; not analytics eligible until source rights permit analytics.';
comment on table public.tei_market_data_quarantine is
  'Rejected CSV rows retained with raw values and validation errors for review.';


create or replace view public.tei_market_data_coverage
with (security_invoker = true) as
select s.source_code,
       'equity_daily_bar'::text as series_type,
       b.instrument_code as series_code,
       count(*)::bigint as observation_count,
       min(b.trade_date) as first_trade_date,
       max(b.trade_date) as last_trade_date,
       max(b.captured_at) as latest_capture_at,
       s.rights_status,
       ('analytics' = any(s.permitted_uses) and s.rights_status='permitted') as analytics_eligible
from public.tei_equity_daily_bars b
join public.tei_market_data_sources s on s.id=b.source_id
group by s.source_code,b.instrument_code,s.rights_status,s.permitted_uses
union all
select s.source_code,
       'index_daily_level'::text,
       d.index_code,
       count(*)::bigint,
       min(d.trade_date),
       max(d.trade_date),
       max(d.captured_at),
       s.rights_status,
       ('analytics' = any(s.permitted_uses) and s.rights_status='permitted')
from public.tei_index_daily_levels d
join public.tei_market_data_sources s on s.id=d.source_id
group by s.source_code,d.index_code,s.rights_status,s.permitted_uses;
