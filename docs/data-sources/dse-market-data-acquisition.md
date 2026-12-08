# DSE market-data acquisition and rights register

## Authoritative source and scope

The Dar es Salaam Stock Exchange is the primary source for Tanzania-listed
market data. Its market-data service describes end-of-day, historical,
reference, index, corporate-event and equity/bond products. It provides
subscription and data-portal access; historical data is an orderable product.

Official entry points:

- DSE market-data services: https://www.dse.co.tz/en/market-data-services/market-data/overview
- DSE data portal / market data: https://investor-v2.dse.co.tz/market-data
- DSE market-data policy: https://www.dse.co.tz/storage/extras/Market%20Data%20Policy%20-FINAL.pdf
- DSE data-vending policy: https://www.dse.co.tz/storage/extras/Data%20Vending%20Policy%20EN%201.2-1.pdf

The DSE policy defines historical data as market data older than 24 hours.
Historical data access is subject to the applicable agreement/order and fees.
The policy says redistribution requires express prior written permission.
The DSE may consider waiving historical-data fees for qualifying educational
activities, subject to its stated conditions. A waiver is not guaranteed.

The DSE website terms also restrict copying, downloading, republishing or
transmitting its website and market data for commercial purposes. Therefore
this project does not scrape public market pages, reverse engineer portal
endpoints, or treat visible prices as a licence to build a redistributable
dataset.

## Acquisition request to DSE

Request a written quotation / academic-use determination for:

1. Daily end-of-day equity history from 1 January 2020 to the latest available
   date: security code, trade date, open, high, low, close, traded volume,
   turnover/value and deal count where supplied.
2. Daily index history for DSEI and TSI, and any other benchmark indices DSE
   confirms can be licensed for the requested use.
3. Per-security and aggregate market-capitalisation history, including the
   valuation date, currency, calculation basis and any shares-outstanding
   inputs needed to reproduce the measure.
4. Instrument reference history: security code, issuer, ISIN, listing status,
   listing/delisting dates, currency and corporate-action identifiers.
5. Delivery format, corrections/revisions policy, publication timestamp,
   data dictionary, source timezone and permitted retention.
6. Explicit permitted uses: private internal research, university/academic
   work, display to authenticated users, non-display analytics, derived
   calculations, exports and any public/commercial redistribution.

Submit the DSE historical-data order / evaluation form and explicitly state
that the requested use is academic research. Ask whether a university/student
academic fee waiver applies, what evidence is required, and whether separate
permission is required for displaying data or derived charts in TEI. The DSE
policy identifies data@dse.co.tz for data enquiries. Obtain the written
agreement and scope before loading any actual market observations.

## Implemented ingestion contract

The application now supports authenticated CSV imports for four distinct
series:

- `equity_daily_bar`: source-reported OHLCV, volume, turnover and deal count.
- `index_daily_level`: source-reported daily index levels.
- `equity_market_cap`: source-reported security market capitalisation.
- `market_daily_summary`: total/domestic market capitalisation, equity
  turnover, volume and deal count.

Each import is bound to a registered source, records the file SHA-256, actor,
capture time and source row reference, and stores accepted rows separately
from quarantined rows. Duplicate keys are not overwritten. Invalid rows are
retained with raw input and validation findings. Each import is transactional.
The endpoint is limited to 25 MiB and requires a global `data_admin` role.

The migration seeds `DSE_OFFICIAL` with rights status `unassessed`. That is
intentional: it permits controlled capture for review but does not make the
data eligible for analytics or publication. The analytics views include only
sources explicitly marked `permitted` with `analytics` in their permitted
uses. No source is automatically approved by this pipeline.

## CSV schemas

Header names are exact and required columns may not be omitted. Unrecognized
columns do not enter normalized observations. Raw row contents are retained
for quarantined records; accepted normalized records retain the source record
reference and source-file hash, not a copy of the original CSV bytes. Original
file retention awaits the separately gated private-storage and malware-scanning
capability.

Equity daily bars:

```csv
instrument_code,trade_date,open_price,high_price,low_price,close_price,volume,turnover,deal_count,currency_code,source_record_reference
CRDB,2026-12-01,500,520,490,510,1000,510000,12,TZS,DSE-report-page-2-row-4
```

Index levels:

```csv
index_code,trade_date,close_level,currency_code,source_record_reference
DSEI,2026-12-01,4200.25,TZS,DSE-index-report-row-1
```

Equity market capitalisation:

```csv
instrument_code,trade_date,market_cap,currency_code,source_record_reference
CRDB,2026-12-01,1500000000000,TZS,DSE-market-summary-row-1
```

Market-wide daily summary:

```csv
trade_date,total_market_cap,domestic_market_cap,equity_turnover,equity_volume,equity_deal_count,currency_code,source_record_reference
2026-12-01,12000000000000,10000000000000,250000000,1250000,84,TZS,DSE-market-summary-row-1
```

The figures above are format examples only, not real DSE observations.

## HTTP import

`POST /api/v1/market-data/imports/csv?source_code=DSE_OFFICIAL&series_type=equity_daily_bar&filename=dse-bars.csv`

Headers:

- `Authorization: Bearer <Supabase access token>`
- `Content-Type: text/csv`

Body: raw UTF-8 CSV bytes. The authenticated user must have a global
`data_admin` role in the server-controlled role-assignment table. A file hash
already imported for the same source is rejected as a duplicate import. Rows
with duplicate instrument/index and trade-date keys are counted and skipped;
invalid rows are quarantined.

## Not yet complete

- DSE agreement, pricing, academic waiver and redistribution terms have not
  been obtained or approved.
- No historical DSE market-price, volume, turnover, index or market-cap data
  has been imported by this change.
- Rights approval is a governance action, not an import option; the DSE source
  remains unassessed by default.
- Security master and corporate-action adjustment history are not yet
  populated. Adjusted price series must not be manufactured without documented
  corporate-action inputs and a reproducible adjustment method.
- Data freshness alerts, scheduled ingestion, reconciliation and frontend
  market dashboards remain separate increments.
- Migration files have not been applied to hosted Supabase and no production
  secrets were changed.
