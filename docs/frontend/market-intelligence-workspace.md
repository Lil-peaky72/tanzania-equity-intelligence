# Market Intelligence workspace

## Purpose

The Market Intelligence workspace provides the human-facing surface for the DSE
market-data ingestion contract. It is an intake and governance workspace, not a
live market terminal. The current API exposes authenticated CSV import only;
there are no market observation read/coverage endpoints in this increment.

## Implemented

- Dedicated route: `/market-intelligence`.
- Overview navigation and module card link to the workspace.
- Rights status is explicit: `DSE_OFFICIAL` remains `unassessed`.
- No market prices, volumes, index levels, market capitalisation or freshness
  metrics are fabricated or inferred. Coverage remains unavailable until
  approved observations and read APIs exist.
- Dataset contract guide for daily equity bars, index levels, security market
  capitalisation and market-wide daily summaries.
- CSV upload through a same-origin Next.js proxy to
  `POST /api/v1/market-data/imports/csv`.
- Browser requires a current Supabase access token for an account with the
  global `data_admin` role. The token is held only in component memory, is not
  written to browser storage, and is cleared after the request.
- Proxy validates source/series/filename/content type, enforces the 25 MiB
  limit, requires HTTPS outside local development, and forwards the bearer
  token to the API. The API remains responsible for authentication and
  authorization.
- Server import response and validation/quarantine counts are shown without
  treating successful capture as rights approval.

## Environment and operational notes

The web server must have `TEI_API_BASE_URL` set to the API origin. This
frontend proxy does not use or expose a service-role credential. The API must
also have its database and Supabase authentication configuration as required
by the ingestion route. No production secrets are changed by this pull request.

The current Postgres adapter stores normalized accepted rows and quarantined
raw rows, but does not retain original CSV file bytes. The UI warns about this
limitation. Private object storage, malware scanning and file retention remain
separate security work.

## Rights and publication boundary

A CSV import does not change source rights. DSE terms and academic-use
permission must be documented by the governance process. The market-data
analytics views must continue to exclude `DSE_OFFICIAL` while its rights status
is not explicitly permitted for analytics. Redistribution remains separately
gated by written permission.

## Not included

- Market observation read endpoints or charts.
- Security master and corporate-action adjustment history.
- Automatic DSE portal scraping, scheduled imports or market alerts.
- Rights approval controls or public data publication.
- Hosted migrations or production deployment.
