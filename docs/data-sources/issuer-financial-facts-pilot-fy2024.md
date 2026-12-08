# FY2024 issuer financial facts — pilot dataset

**Dataset:** `tei-issuer-financial-facts-fy2024-pilot`  
**Version:** 0.1.0  
**Capture date:** 8 December 2026  
**Status:** Research capture; not approved for public analytical publication.

## What is included

This initial manually transcribed pilot contains selected FY2024 facts from issuer-published annual reports for CRDB Bank Plc, NMB Bank Plc and Tanzania Breweries Plc. It is deliberately limited to reported financial facts. It contains no market prices, trading volumes, DSE indices, market capitalisation or valuation multiples.

The machine-readable observations are in `data/reference/issuer-financial-facts-fy2024.json`.

## Selected observations

### CRDB Bank Plc

| Metric | FY2024 | Unit / scope |
|---|---:|---|
| Profit after tax | 551.5 | TZS billion, Group |
| Total assets | 16,698.8 | TZS billion, Group |
| Earnings per share | 211.2 | TZS/share, Group |
| Return on equity | 27.7% | Group |
| Cost-to-income ratio | 45.7% | Group |
| Non-performing loan ratio | 2.9% | Group |

Source: [CRDB 2024 Integrated Report and Consolidated Financial Statements](https://crdbbank.co.tz/storage/app/media/Our%20Investors/Annual%20Reports/CRDB%20Bank%20IR%202024_QR.pdf#page=4), printed pages 4–5, “A snapshot of Group Performance” and “Key Ratios”.

### NMB Bank Plc

| Metric | FY2024 | Unit / scope |
|---|---:|---|
| Profit before tax | 931 | TZS billion, Bank; rounded as reported |
| Profit after tax | 647 | TZS billion, Bank; rounded as reported |
| Total income | 1,637 | TZS billion, Bank; rounded as reported |
| Cost-to-income ratio | 38% | Bank; rounded as reported |

Source: [NMB Integrated Annual Report 2024](https://www.nmbbank.co.tz/images/documents/NMB_Intergrated_Annual_Report_2024.pdf#page=81), printed page 49, CFO's Statement and Table 11, “Profit & Loss Summary”.

### Tanzania Breweries Plc

| Metric | FY2024 | Unit / scope |
|---|---:|---|
| Revenue | 1,467,458 | TZS million, Group |
| Operating profit | 275,722 | TZS million, Group |
| Profit before tax | 231,647 | TZS million, Group |
| Profit from continuing operations | 163,074 | TZS million, Group |

Source: [TBL 2024 Annual Report and Financial Statements](https://tanzaniabreweries.co.tz/sites/g/files/wnfebl10571/files/2025-07/2024_Annual_Report_TBL_July.pdf#page=61), consolidated statement of profit or loss for the year ended 31 December 2024.

## Data quality and use restrictions

- The facts are transcribed from publisher-hosted reports; the PDFs are not mirrored in this repository.
- Every value retains issuer, period, reporting scope, unit, precision, source URL and table/page locator.
- CRDB values are Group figures. NMB's CFO summary values are Bank figures. TBL values are Group figures. Do not compare these indiscriminately.
- NMB summary values are rounded in the report. They must not be mixed with exact audited statement values without preserving the distinction.
- Publication/availability timestamps and a full maker-checker review have not been completed. These observations are **not point-in-time eligible** and must not be passed to the factor-scoring module.
- The extract is not a complete financial statement dataset. It is not sufficient to calculate P/E, P/B, ROIC, free cash flow yield or a cross-sector composite factor.
- Source links are provided for verification. No permission to republish source PDFs or DSE market data is implied.
- Before the values are displayed to external users, used in investment research outputs, or loaded into production persistence, complete source-rights review, independent verification, and the project's approval workflow.

## Next data acquisition priorities

1. Verify report publication timestamps and transcribe audited statement line items with exact reporting scope.
2. Add issuer-specific mapping dictionaries so banking and non-financial issuers are not compared using inappropriate metrics.
3. Obtain written DSE permission or the applicable education agreement before adding historical prices, turnover, market capitalisation, or corporate-action market series.
4. Add BoT and NBS macroeconomic series only after source-specific rights and reuse conditions are recorded.
