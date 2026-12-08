# Market-data API security verification

The authenticated DSE CSV import endpoint is covered by HTTP-boundary tests
that verify:

- Missing bearer credentials fail with HTTP 401.
- An authenticated analyst without the global `data_admin` role fails with
  HTTP 403.
- Unsupported content types fail before CSV parsing.
- Non-CSV filenames and empty request bodies fail closed.
- CSV parser and ingestion unit tests separately verify registered-source
  lookup, schema validation, row quarantine, duplicate handling and rights
  status preservation.

These tests do not grant access to DSE market data or change the source rights
register. The DSE source remains unassessed until written permission and
permitted-use scope are recorded. The HTTP import route continues to require a
global data-admin role; issuer-scoped import delegation is not implemented.
