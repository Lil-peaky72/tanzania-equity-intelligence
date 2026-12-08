# TOL Gases historical financial facts — FY2020 to FY2025

**Capture date:** 8 December 2026  
**Status:** Research capture; not approved for publication or automated investment scoring.  
**Coverage:** Six issuer-year datasets, 40 selected facts.

## Coverage and sources

| Financial year | Facts | Primary source | Reporting basis |
|---|---:|---|---|
| FY2020 | 5 | TOL Gases audited financial statements 2020 | Company |
| FY2021 | 7 | FY2022 audited report comparative | Company |
| FY2022 | 7 | TOL Gases audited financial statements 2022 | Company |
| FY2023 | 7 | TOL Gases audited financial statements 2023 | Company |
| FY2024 | 7 | FY2025 audited report comparative | Company |
| FY2025 | 7 | TOL Gases audited financial statements 2025, filed with DSE | Company |

Source documents are linked in each dataset JSON. Monetary statement values originally reported in TZS thousands are converted to TZS million by dividing by 1,000. Earnings per share remains TZS per share.

## Comparability and controls

1. TOL Gases is represented on a Company basis. Do not label these records as Group consolidated.
2. FY2021 is sourced from the FY2022 audited comparative, and FY2024 from the FY2025 audited comparative. Later comparative presentations are retained as reported; analysts should reconcile them against the originally published annual reports before restatement-sensitive use.
3. FY2020 EPS is omitted because the source's displayed decimal/unit presentation conflicts with the per-share figure in the chairman's statement. No unit correction is guessed.
4. Source approval or audit-signing dates do not establish public-availability timestamps. The dataset importer therefore leaves publication dates unset.
5. All facts remain `research_capture_not_approved_for_publication`. Independent maker-checker verification and governance approval are required.
6. No DSE market prices, volumes, turnover, index values, market capitalisation or valuation multiples are included.

## Files

- `data/reference/issuer-financial-facts-fy2020-tol-gases-addendum.json`
- `data/reference/issuer-financial-facts-fy2021-tol-gases-addendum.json`
- `data/reference/issuer-financial-facts-fy2022-tol-gases-addendum.json`
- `data/reference/issuer-financial-facts-fy2023-tol-gases-addendum.json`
- `data/reference/issuer-financial-facts-fy2024-tol-gases-addendum.json`
- `data/reference/issuer-financial-facts-fy2025-tol-gases-addendum.json`

The six files are period-separated so they can pass through the existing one-period issuer dataset import workflow independently.
