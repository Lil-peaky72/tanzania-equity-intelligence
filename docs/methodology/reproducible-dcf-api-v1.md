# Reproducible FCFF DCF API — Version 1

**Route:** `POST /api/v1/calculations/dcf/reproducible`  
**Status:** Stateless calculation endpoint; provenance is returned, not persisted.  
**Authentication:** Same service authentication boundary as the other calculation endpoints.

## Request

The request accepts the existing FCFF DCF assumptions plus:

- `valuation_date`: ISO calendar date identifying the valuation date;
- `currency_code`: three-letter uppercase currency code (for example, `TZS`).

All monetary assumptions must already be expressed in the same currency and valuation-date basis. The endpoint does not convert currencies, fetch source data, align reporting periods, or infer assumptions.

## Response

The response returns:

- `calculation` and `methodology_version`;
- the normal DCF result, with Decimal values serialized as strings;
- `provenance`, containing valuation date, currency, canonical input/result snapshots and SHA-256 fingerprints.

The input fingerprint changes when a named assumption or valuation context changes. The result fingerprint binds the model identity/version, valuation date, currency and exact calculation result. Equivalent request payloads produce deterministic fingerprints.

## Intended use

A client may retain the complete response as a research calculation artifact. Retain the snapshots as well as the hashes: a hash alone cannot explain or reconstruct a valuation. A future authenticated persistence layer should link the run to approved observation revision IDs, source evidence, actor identity, review events and calculation timestamp.

## Limitations

- No calculation-run database record is created.
- No source evidence or issuer observations are automatically attached.
- The caller supplies the currency and valuation date; neither is independently verified.
- A fingerprint proves only that a later snapshot matches the same bytes. It does not prove the assumptions are true, sources are licensed, or the valuation is approved.
- Existing `POST /api/v1/calculations/dcf` behavior is unchanged.
