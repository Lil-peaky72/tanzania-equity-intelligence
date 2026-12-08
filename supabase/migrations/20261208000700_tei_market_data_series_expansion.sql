-- The CSV importer supports four series. Keep the database enum/check in sync.
alter table public.tei_market_data_import_batches
  drop constraint if exists tei_market_data_import_batches_series_type_check;
alter table public.tei_market_data_import_batches
  add constraint tei_market_data_import_batches_series_type_check
  check (series_type in (
    'equity_daily_bar','index_daily_level','equity_market_cap','market_daily_summary'
  ));
