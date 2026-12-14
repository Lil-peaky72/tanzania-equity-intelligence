# Approved-observation FCFF DCF bridge

**Status:** Implemented in API code; staging and hosted-database verification remain outstanding.

The issuer-report workflow now exposes:

`POST /api/v1/issuer-reports/{report_id}/valuations/dcf`

The endpoint uses the authenticated actor context and the durable workflow store. It reads only observations returned by the approved-observation query, then requires the analyst to map each DCF input to a concept code. It does not infer statement taxonomy or select a value by label.

## Request

All dates are ISO calendar dates. Rates are decimal fractions (0.12 means 12%). Send financial decimals as strings.

```json
{
  "period_start": "2025-01-01",
  "period_end": "2025-12-31",
  "valuation_date": "2026-12-08",
  "currency_code": "TZS",
  "monetary_unit": "TZS",
  "share_unit": "shares",
  "free_cash_flow_concept_code": "FCFF",
  "net_debt_concept_code": "NET_DEBT",
  "diluted_shares_concept_code": "DILUTED_SHARES",
  "other_claims_concept_code": null,
  "non_operating_assets_concept_code": null,
  "forecast_growth_rates": ["0.10", "0.08", "0.06", "0.05", "0.04"],
  "wacc": "0.15",
  "terminal_growth_rate": "0.04"
}
```

Concept codes above are illustrative only. They are not a canonical TEI taxonomy. The analyst must select the exact approved codes available for the report and confirm that each represents the intended economic measure.

## Controls

- Actor must have an issuer-scoped or global analyst/data-admin grant.
- Report period must exactly match the selected observation period.
- Valuation date cannot precede the financial period end.
- Currency must match the report and every selected monetary observation.
- Monetary and share units must match the explicit unit labels in the request.
- Only one approved fact per concept and report period is accepted. Missing, duplicate, stale, pending, rejected, or ambiguous values fail closed.
- Supported scale factors are units, thousands, millions, and billions (including documented short aliases). Unknown scale labels are rejected rather than guessed.
- The base-year FCFF must be positive. Every explicit forecast growth rate is supplied by the analyst; no growth is inferred from a historical series.
- Net debt must be a directly approved concept. The bridge does not silently derive net debt from separate debt and cash values.
- Optional other claims and non-operating assets are zero only when their concept mappings are omitted; mapped values must themselves be approved.
- The response includes the DCF result, canonical input/result snapshots, SHA-256 fingerprints, and source/review lineage for every selected observation.
- A valuation-calculated audit event records the report, model version, fingerprints, and selected candidate IDs. The full canonical input/result snapshots and selected source-observation lineage are also persisted in the append-only `tei_valuation_runs` table.

## Revision safety

An earlier approval must not remain analytically eligible after a newer correction revision is created. The PostgreSQL approved-observation query therefore returns an approval only when it applies to the candidate's current latest revision (or when no revision exists and the approval applies to the original candidate). A new revision must pass validation and a separate review decision before it can feed the DCF bridge. The valuation request opens a transaction, reads the eligible candidate IDs, locks those candidate rows, re-reads the approved set, calculates, persists the immutable run snapshot, and appends the audit event before committing. This prevents a concurrent revision from making an old approval feed the calculation and ensures a failed persistence write also rolls back the audit event.

The new `20261214000100_tei_valuation_run_snapshots.sql` migration must be applied to the target database before deploying this API version. `GET /api/v1/issuer-reports/{report_id}/valuations` returns issuer-scoped immutable run history to actors with a workspace role; reads are restricted by RLS to the same roles. Writes go through the authenticated API's transaction-scoped PostgreSQL adapter. The live issuer workspace shows saved runs with hashes and selected source lineage.

## Financial model

The bridge uses the versioned TEI FCFF DCF engine:

1. Scale and validate the approved historical FCFF base.
2. Apply each explicitly supplied annual growth rate sequentially to create next-year through final explicit forecast FCFF.
3. Discount explicit FCFF using the supplied WACC.
4. Calculate terminal value using the Gordon-growth method at the end of the final explicit forecast year.
5. Subtract approved net debt and optional other claims; add optional non-operating assets.
6. Divide equity value by approved diluted shares.

The result is a model output, not an investment recommendation. Source rights remain independent from accounting approval; internal calculation does not grant public redistribution rights.

## Verification

The API test suite includes synthetic cases for approved-value selection, period/currency/unit/scale mismatches, ambiguous mappings, authorization, audit logging, and stale approvals after a new revision. Independent formula benchmarks separately cover CAPM, WACC, single- and multi-stage DDM, DCF, bond price/YTM, duration/convexity/DV01, and portfolio stress calculations.

Hosted staging, Supabase migrations/RLS, private storage, ClamAV, and a live authenticated end-to-end run are still required before this workflow can be considered operational.
