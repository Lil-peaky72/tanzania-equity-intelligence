\set ON_ERROR_STOP on
DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='anon') THEN CREATE ROLE anon NOLOGIN; END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='authenticated') THEN CREATE ROLE authenticated NOLOGIN; END IF;
END $$;
\ir ../supabase/migrations/20261208000500_tei_dse_market_data_ingestion.sql
\ir ../supabase/migrations/20261208000600_tei_dse_market_capitalisation.sql

DO $$
DECLARE
  source_uuid uuid := 'd5e0f6b1-2b4f-4e5c-8d30-1c8a9b4e2d10';
  batch_uuid uuid := 'd5e0f6b1-2b4f-4e5c-8d30-1c8a9b4e2d11';
  before_count bigint;
  after_count bigint;
BEGIN
  IF has_table_privilege('anon','public.tei_equity_daily_bars','SELECT')
     OR has_table_privilege('authenticated','public.tei_equity_daily_bars','SELECT') THEN
    RAISE EXCEPTION 'browser roles unexpectedly have direct market-data table access';
  END IF;

  INSERT INTO public.tei_market_data_import_batches
    (id,source_id,series_type,filename,content_sha256,imported_by,imported_at,
     accepted_count,quarantined_count,duplicate_count,status)
  VALUES
    (batch_uuid,source_uuid,'equity_daily_bar','smoke.csv',repeat('a',64),
     'ci-smoke',now(),1,0,0,'completed');

  INSERT INTO public.tei_equity_daily_bars
    (id,batch_id,source_id,instrument_code,trade_date,open_price,high_price,
     low_price,close_price,volume,turnover,deal_count,currency_code,
     source_record_reference,captured_at)
  VALUES
    ('d5e0f6b1-2b4f-4e5c-8d30-1c8a9b4e2d12',batch_uuid,source_uuid,'CI_TEST',
     date '2026-12-01',100,110,90,105,1000,105000,10,'TZS','ci-fixture',now());

  SELECT count(*) INTO before_count FROM public.tei_analytics_equity_daily_bars
   WHERE instrument_code='CI_TEST';
  IF before_count <> 0 THEN RAISE EXCEPTION 'unassessed source leaked into analytics view'; END IF;

  UPDATE public.tei_market_data_sources
     SET rights_status='permitted',terms_version='ci-test-v1',
         rights_reviewed_at=now(),permitted_uses=ARRAY['analytics'],
         rights_review_notes='CI-only permission fixture'
   WHERE id=source_uuid;

  SELECT count(*) INTO after_count FROM public.tei_analytics_equity_daily_bars
   WHERE instrument_code='CI_TEST';
  IF after_count <> 1 THEN RAISE EXCEPTION 'permitted source missing from analytics view'; END IF;
END $$;
