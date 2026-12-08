# FY2025 issuer financial facts — pilot dataset

**Dataset:** `tei-issuer-financial-facts-fy2025-pilot`  
**Version:** 0.1.0  
**Capture date:** 8 December 2026  
**Status:** Research capture; not approved for public analytical publication.

## Scope

This extract adds selected FY2025 facts for CRDB Bank Plc, NMB Bank Plc and Tanzania Breweries Plc. The machine-readable observations are in `data/reference/issuer-financial-facts-fy2025.json`.

The figures are sourced from issuer-published annual reports. No DSE prices, volumes, turnover, index values, market capitalisation or valuation multiples are included.

## Selected facts

### CRDB Bank Plc — Group

| Metric | FY2025 | Unit |
|---|---:|---|
| Profit before tax | 1,030.5 | TZS billion |
| Profit after tax | 728.6 | TZS billion |
| Total assets | 22,308.9 | TZS billion |
| Customer deposits | 14,930.5 | TZS billion |
| Net loans and advances | 13,723.3 | TZS billion |
| Return on equity | 29.5% | Percent |
| Cost-to-income ratio | 41.6% | Percent |
| NPL ratio | 2.9% | Percent |
| Earnings per share | 280.4 | TZS/share |

Source: [CRDB 2025 Integrated Report and Consolidated Financial Statements](https://crdbbank.co.tz/storage/app/media/Our%20Investors/Annual%20Reports/crdb-ir-2025-8th-may-2026.pdf), 2025 Performance Snapshot and Five-Year Highlights.

### NMB Bank Plc — Group consolidated

| Metric | FY2025 | Unit |
|---|---:|---|
| Profit before tax | 1,066.731 | TZS billion |
| Profit after tax | 760.064 | TZS billion |
| Total income | 1,825 | TZS billion |
| Net interest income | 1,191.080 | TZS billion |
| Total assets | 17,616 | TZS billion |
| Net loans and advances | 10,430 | TZS billion |
| Customer deposits | 12,374 | TZS billion |
| Return on average equity | 27% | Percent |
| Cost-to-income ratio | 38% | Percent |
| NPL ratio | 2.5% | Percent |
| Earnings per share | 1,519.34 | TZS/share |

Source: [NMB Integrated Annual Report 2025](https://www.nmbbank.co.tz/images/documents/NMB_Integrated_Annual_Report_2025.pdf), Selected Financial Metrics and Consolidated Statement of Profit or Loss. TZS-million audited statement amounts are converted to TZS billion where precision is retained; the summary metrics remain rounded as published.

### Tanzania Breweries Plc — Group consolidated

| Metric | FY2025 | Unit |
|---|---:|---|
| Revenue | 1,657,831 | TZS million |
| Gross profit | 630,323 | TZS million |
| Operating profit | 373,128 | TZS million |
| Profit before tax | 368,073 | TZS million |
| Profit for the year | 236,047 | TZS million |
| Earnings per share | 689 | TZS/share |

Source: [TBL 2025 Annual Report and Financial Statements](https://tanzaniabreweries.co.tz/sites/g/files/wnfebl10571/files/2026-06/TBL2025AnnualReport_0.pdf), Financial Review, Consolidated Statement of Profit or Loss and Note 12 (Earnings per Share).

## Comparability and controls

- Bank metrics are sector-specific. Do not rank banks against brewers using raw profit, assets, margins or leverage without a documented sector-normalisation method.
- CRDB and NMB selected summary ratios are rounded to the precision shown; audited statement amounts retain their reported precision.
- TBL statement amounts are in TZS millions. Do not confuse them with DSE Financials' TZS-thousands display convention.
- Group reporting boundaries include subsidiaries; they are not necessarily equivalent to parent-company-only figures.
- The source reports do not provide a consistently verified public-availability timestamp in this extract. These facts are not eligible for historical point-in-time factor scoring.
- Source references and values require TEI's independent maker-checker verification before external publication or production use.
- The extract is not a full set of financial statements and is insufficient on its own for complete valuation or cross-sectional factor construction.

## Data acquisition boundaries

Issuer annual reports are the primary source for this pilot. DSE's financial filings portal also exposes free headline figures and original filings, while some standardised statements, comparisons and exports require a subscription. DSE market-data redistribution is separately governed by its data vending policy. This repository does not mirror or redistribute licensed exchange data.

## Next steps

1. Reconcile FY2024 and FY2025 metrics to the audited statement lines and standardise unit conversions.
2. Add more listed issuers and earlier years using issuer-published annual reports.
3. Add point-in-time availability only when report publication timestamps are evidenced.
4. Keep bank, insurance, investment and non-financial issuer taxonomies separate.
5. Complete independent review and source-rights approval before connecting this capture to production analytics.
