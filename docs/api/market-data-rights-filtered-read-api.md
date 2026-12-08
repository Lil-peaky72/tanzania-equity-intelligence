# Rights-filtered market-data read API

The market-data API now separates three views of the market-data register:

- `GET /api/v1/market-data/sources` returns source and rights metadata.
- `GET /api/v1/market-data/coverage` returns observation coverage and an
  explicit analytics-eligibility flag.
- `GET /api/v1/market-data/equity-daily-bars` and
  `GET /api/v1/market-data/index-daily-levels` return bounded observations
  only from the rights-filtered analytics views.

Read endpoints require an authenticated global market-data reader, analyst,
validator, reviewer or data-admin role. Issuer-scoped grants do not grant
cross-market access because the market-data tables are not yet partitioned
into issuer scopes.

Every analytical query reads only sources where `rights_status='permitted'`
and `permitted_uses` contains `analytics`. Captured-but-unlicensed records
remain invisible to the analytical endpoints. Coverage/source metadata may
still indicate that a dataset exists and is rights-blocked; it does not return
the underlying prices or volumes.

All date queries require explicit start and end dates, reject inverted ranges,
and cap the response at 2,000 observations. Results retain source code,
source-record reference, capture timestamp, currency and adjustment basis.

The DSE source remains `unassessed`; these endpoints must return no DSE
analytics observations until the rights register records written permission
and the exact analytics use. No market data is fabricated or seeded.
