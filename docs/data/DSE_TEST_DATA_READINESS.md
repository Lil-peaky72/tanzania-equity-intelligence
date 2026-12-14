# DSE test-data readiness

## Data classification

| Information | Classification | Status |
|---|---|---|
| Existing issuer FY2020-FY2025 JSON facts | Research capture | `research_capture_not_approved_for_publication` |
| DSE official source record | Source rights | `unassessed` |
| Licensed DSE historical prices/volumes/index levels | Unavailable | Written permission not obtained |
| Synthetic CSV fixtures | Test-only | Clearly synthetic and staging-only |

The `DSE_OFFICIAL` source remains unassessed. No public display or redistribution
gate is enabled by the staging fixtures.

## Existing research-capture import

The repository contains 32 issuer/reference JSON files. Controlled validation
produced:

- 32 accepted files
- 408 accepted observation candidates
- 0 rejected files
- 0 duplicate observations
- 0 conflicting observations
- 0 approved observations

The summary is recorded in
`docs/data/issuer-research-capture-import-summary.json`.

Every candidate retains source title, publisher, URL, locator, currency/unit,
period, submitted/retrieved timestamps and unapproved classification. No
candidate was promoted to an approved financial observation.

## Synthetic market fixtures

Synthetic fixtures are under `data/test-fixtures/dse/`. Codes use `SYNTH_TEST`
and `SYNTH_INDEX`; source references contain `synthetic-interface-fixture`.
They cover equity bars, index levels, market capitalisation and market summary
series. They must never be relabelled as real DSE data.

## CSV import contracts

The existing importer validates exact required headers, UTF-8 content, finite
non-negative decimals, aware timestamps, duplicate keys, file hashes and source
registration. Invalid rows are quarantined and exact file hashes are recorded.

## Staging workflow result

- File-hash/idempotency logic: implemented and covered by API tests.
- Invalid-row quarantine: implemented and covered by API tests.
- Duplicate detection: implemented and covered by API tests.
- Rights-filtered analytics: passed in the isolated PostgreSQL smoke test.
- Synthetic fixture test data: prepared and clearly labelled.
