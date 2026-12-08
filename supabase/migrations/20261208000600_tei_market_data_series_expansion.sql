-- Complete all market-data series supported by the ingestion application.
-- No market observations are seeded; DSE rights remain unassessed.
alter table public.tei_market_data_import_batches
  drop constraint if exists tei_market_data_import_batches_series_type_check;
alter table public.tei_market_data_import_batches
  add constraint tei_market_data_import_batches_series_type_check
  check (series_type in (
    'equity_daily_bar','index_daily_level','equity_market_cap','market_daily_summary'
  ));

create table if not exists public.tei_equity_market_cap_snapshots (
  id uuid primary key,
  batch_id uuid not null references public.tei_market_data_import_batches(id),
  source_id uuid not null references public.tei_market_data_sources(id),
  instrument_code text not null,
  trade_date date not null,
  market_cap numeric not null check (market_cap >= 0),
  currency_code char(3) not null,
  source_record_reference text not null,
  captured_at timestamptz not null,
  unique(source_id,instrument_code,trade_date)
);

create table if not exists public.tei_market_daily_summaries (
  id uuid primary key,
  batch_id uuid not null references public.tei_market_data_import_batches(id),
  source_id uuid not null references public.tei_market_data_sources(id),
  trade_date date not null,
  total_market_cap numeric not null check (total_market_cap >= 0),
  domestic_market_cap numeric not null check (domestic_market_cap >= 0),
  equity_turnover numeric not null check (equity_turnover >= 0),
  equity_volume numeric not null check (equity_volume >= 0),
  equity_deal_count integer not null check (equity_deal_count >= 0),
  currency_code char(3) not null,
  source_record_reference text not null,
  captured_at timestamptz not null,
  unique(source_id,trade_date)
);

create index if not exists tei_market_caps_instrument_date_idx
  on public.tei_equity_market_cap_snapshots(instrument_code,trade_date desc);
create index if not exists tei_market_summaries_trade_date_idx
  on public.tei_market_daily_summaries(trade_date desc);

alter table public.tei_equity_market_cap_snapshots enable row level security;
alter table public.tei_market_daily_summaries enable row level security;
revoke all on public.tei_equity_market_cap_snapshots,
  public.tei_market_daily_summaries from anon,authenticated;

create or replace view public.tei_analytics_equity_market_caps
with (security_invoker = true) as
select m.id,m.instrument_code,m.trade_date,m.market_cap,m.currency_code,
       m.source_id,m.source_record_reference,m.captured_at,s.source_code
from public.tei_equity_market_cap_snapshots m
join public.tei_market_data_sources s on s.id=m.source_id
where s.rights_status='permitted' and 'analytics'=any(s.permitted_uses);

create or replace view public.tei_analytics_market_daily_summaries
with (security_invoker = true) as
select m.id,m.trade_date,m.total_market_cap,m.domestic_market_cap,
       m.equity_turnover,m.equity_volume,m.equity_deal_count,m.currency_code,
       m.source_id,m.source_record_reference,m.captured_at,s.source_code
from public.tei_market_daily_summaries m
join public.tei_market_data_sources s on s.id=m.source_id
where s.rights_status='permitted' and 'analytics'=any(s.permitted_uses);

create or replace view public.tei_market_data_coverage
with (security_invoker = true) as
select s.source_code,'equity_daily_bar'::text as series_type,
       b.instrument_code as series_code,count(*)::bigint as observation_count,
       min(b.trade_date) as first_trade_date,max(b.trade_date) as last_trade_date,
       max(b.captured_at) as latest_capture_at,s.rights_status,
       (s.rights_status='permitted' and 'analytics'=any(s.permitted_uses)) as analytics_eligible
from public.tei_equity_daily_bars b
join public.tei_market_data_sources s on s.id=b.source_id
group by s.source_code,b.instrument_code,s.rights_status,s.permitted_uses
union all
select s.source_code,'index_daily_level'::text,d.index_code,count(*)::bigint,
       min(d.trade_date),max(d.trade_date),max(d.captured_at),s.rights_status,
       (s.rights_status='permitted' and 'analytics'=any(s.permitted_uses))
from public.tei_index_daily_levels d
join public.tei_market_data_sources s on s.id=d.source_id
group by s.source_code,d.index_code,s.rights_status,s.permitted_uses
union all
select s.source_code,'equity_market_cap'::text,m.instrument_code,count(*)::bigint,
       min(m.trade_date),max(m.trade_date),max(m.captured_at),s.rights_status,
       (s.rights_status='permitted' and 'analytics'=any(s.permitted_uses))
from public.tei_equity_market_cap_snapshots m
join public.tei_market_data_sources s on s.id=m.source_id
group by s.source_code,m.instrument_code,s.rights_status,s.permitted_uses
union all
select s.source_code,'market_daily_summary'::text,'MARKET'::text,count(*)::bigint,
       min(m.trade_date),max(m.trade_date),max(m.captured_at),s.rights_status,
       (s.rights_status='permitted' and 'analytics'=any(s.permitted_uses))
from public.tei_market_daily_summaries m
join public.tei_market_data_sources s on s.id=m.source_id
group by s.source_code,s.rights_status,s.permitted_uses;

comment on view public.tei_market_data_coverage is
  'Coverage metadata only; analytics endpoints read only from rights-filtered views.';
