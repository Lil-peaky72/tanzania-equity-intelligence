# Historical issuer financial facts — FY2020 to FY2023

**Capture date:** 8 December 2026  
**Status:** Research capture; not approved for publication or automated investment scoring.  
**Datasets:** `data/reference/issuer-financial-facts-fy2020.json` through `issuer-financial-facts-fy2023.json`.

## Coverage

This historical pilot adds 20 issuer-year records and 172 selected facts across five DSE-listed issuers:

| Issuer | Sector grouping | FY2020 | FY2021 | FY2022 | FY2023 | Reporting scope |
|---|---|---:|---:|---:|---:|---|
| CRDB Bank Plc | Banks | Yes | Yes | Yes | Yes | Group |
| NMB Bank Plc | Banks | Yes | Yes | Yes | Yes | Bank |
| Tanzania Cigarette Plc (TCC) | Commercial Services (Tobacco) | Yes | Yes | Yes | Yes | Company |
| Tanzania Breweries Plc (TBL) | Consumer Goods | Yes | Yes | Yes | Yes | Group |
| DCB Commercial Bank Plc | Banks | Yes | Yes | Yes | Yes | Bank |

The data files are deliberately split by financial year because TEI's existing governance import adapter accepts one reporting period per dataset and rejects duplicate issuer/metric combinations. FY2024 is split into the existing CRDB/NMB/TBL file and a separate TCC/DCB addendum; these files have disjoint issuer sets. Each file can therefore be submitted independently through the existing pending-review workflow.

## Source and metric approach

- CRDB: Group annual-report highlights, audited financial statements and five-year trend disclosures.
- NMB: Bank's Five-Year Summary in the FY2023 Integrated Annual Report. It reports historical bank-scope figures for FY2020–FY2023.
- TCC: FY2020 annual report; FY2021 issuer financial-results release; FY2022/FY2023 audited statements in the FY2023 Integrated Report.
- TBL: FY2020 annual report; FY2021 audited comparative in the FY2022 annual report; FY2022/FY2023 comparative statements in the FY2023 audited annual report.
- DCB: FY2020 comparative in the FY2021 audited financial statements; FY2021 comparative and FY2022 statements in the FY2022 audited financial statements; FY2023 annual financial statements.

All monetary values preserve the source unit and precision. Each fact has a source locator. Bank profitability, asset-quality and efficiency ratios are bank metrics and should not be ranked directly against non-financial companies.

## Material comparability notes

1. **Scope:** CRDB and TBL are Group; NMB and DCB are Bank; TCC is Company. The scope is attached to every fact. NMB's FY2025 pilot is Group scope, whereas FY2020–FY2024 historical facts are Bank scope. Do not silently join those series.
2. **TCC FY2021 precision:** The issuer's FY2021 financial-results release reports selected figures rounded to TZS 0.1 billion. The values are represented in TZS million only as a unit conversion, and their precision metadata explicitly retains the rounded source precision.
3. **TBL FY2022 presentation:** FY2022 comparative figures are taken from the FY2023 audited report's comparative presentation where specified. This preserves the later report's classification basis. Original FY2022 annual-report presentation can differ for selected subtotals and EPS.
4. **DCB FY2021 restatement:** FY2021 values use the prior-year comparative in DCB's FY2022 audited statements, which restates the FY2021 result. The originally reported FY2021 disclosure differs materially. The restated comparative is retained, not blended with the original disclosure.
5. **Negative values:** DCB losses and negative ratios remain negative decimal strings. Downstream calculations must not take absolute values or treat losses as missing.
6. **Point-in-time use:** Report approval and audit-signing dates do not establish when each report became publicly available. Historical public-availability timestamps remain unverified. These captures are not eligible for point-in-time factor scoring until that evidence is recorded.
7. **Market data:** No DSE prices, volumes, turnover, indices, market capitalisation or valuation multiples are included. The DSE's licensed market-data products are outside this free issuer-financials pilot.

## Governance and next controls

These files use the existing `research_capture_not_approved_for_publication` status and are compatible with the existing issuer dataset import adapter. The adapter creates pending observation candidates only; it does not approve, persist or publish facts. An analyst must independently reconcile the facts to the issuer reports, confirm public-availability dates, and complete maker-checker approval.

## Follow-on work

The FY2020–FY2023 datasets now complement the FY2024 bridge addendum and the FY2025 TCC/DCB pilot. Together with the existing FY2024 CRDB/NMB/TBL and FY2025 CRDB/NMB/TBL datasets, this gives the first five-issuer financial history from FY2020 to FY2025. Remaining work for a production-grade DSE-wide panel is broader issuer coverage, concept harmonisation, review of restatements and scope changes, evidence of public-availability timestamps, and sector-specific peer-group definitions. Do not infer missing observations or interpolate annual facts.
