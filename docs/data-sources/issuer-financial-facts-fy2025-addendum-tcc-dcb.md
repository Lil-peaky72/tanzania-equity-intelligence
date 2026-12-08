# FY2025 issuer financial facts — TCC and DCB addendum

**Dataset:** `tei-issuer-financial-facts-fy2025-addendum-tcc-dcb`  
**Version:** 0.1.0  
**Capture date:** 8 December 2026  
**Status:** Research capture; not approved for public analytical publication.

## Purpose

This addendum extends the FY2025 issuer facts pilot with Tanzania Cigarette Public Limited Company (TCC) and DCB Commercial Bank Plc. Machine-readable facts are in `data/reference/issuer-financial-facts-fy2025-addendum-tcc-dcb.json`.

## TCC Plc — company financial statements

| Metric | FY2025 | FY2024 | Unit |
|---|---:|---:|---|
| Revenue | 507,281 | 454,629 | TZS million |
| Gross profit | 314,146 | 280,085 | TZS million |
| Profit before tax | 195,688 | 168,412 | TZS million |
| Profit for the year | 135,381 | 115,273 | TZS million |
| Total assets | 396,483 | 374,670 | TZS million |
| Earnings per share | 1,354 | 1,153 | TZS/share |
| Return on equity | 55% | 60% | Percent |

Source: [TCC Plc Integrated Report 2025 — audited financial statements](https://dse.co.tz/storage/securities/TCC/financial_statement/Annual/xxfd56DjlpDQsZcZzV41WACrQUTT1Q2cSkwkEQmb.pdf), statement of profit or loss and statement of financial position, printed pages 142–145; EPS note 14, printed page 167; issuer KPI table, printed page 119.

The audited statement amounts are in TZS millions, rounded to the nearest million. The scope is the company financial statements and is not relabelled as consolidated group data.

## DCB Commercial Bank Plc — Bank financial statements

| Metric | FY2025 | FY2024 | Unit |
|---|---:|---:|---|
| Total operating income | 19,350.139 | 17,157.528 | TZS million |
| Net interest income | 15,344.481 | 13,043.647 | TZS million |
| Loss before tax | (346.670) | (1,715.308) | TZS million |
| Loss for the year | (634.675) | (969.043) | TZS million |
| Total assets | 260,844.199 | 259,136.309 | TZS million |
| Customer deposits | 150,526.851 | 152,039.156 | TZS million |
| Net loans and advances | 133,317.973 | 132,406.004 | TZS million |
| Earnings per share | (3.31) | (5.95) | TZS/share |

Source: [DCB Commercial Bank Plc Annual Report and Financial Statements 2025](https://www.dcb.co.tz/storage/files/MpCq5ELdTzj8xMpFnhtsUN257lv3rInYgccNH5WH.pdf), audited statement of profit or loss, printed page 127; statement of financial position, printed page 128; performance indicators, printed page 68. The independent auditor's report is dated 31 March 2026.

The DCB audited statements are presented in TZS thousands. This dataset converts statement values to TZS millions by dividing by 1,000, retaining three decimal places. The scope is the Bank financial statements. The negative earnings and losses are intentionally retained as negative values.

## Comparability, provenance and controls

- TCC's selected facts are from company financial statements; DCB's selected facts are from Bank financial statements. Neither should be described as consolidated group data in this extract.
- TCC values are rounded to TZS million; DCB values are converted from TZS thousands to TZS million. Keep precision metadata attached.
- Negative values are valid financial observations, not missing data. Any downstream factor calculation must apply metric-specific treatment and must not silently take absolute values.
- Bank metrics are not directly comparable to non-financial company metrics. Use sector-specific definitions and peer groups.
- The auditor report date or Board approval date is not the same as the verified public-availability timestamp. These facts cannot be used for historical point-in-time scoring until public availability is evidenced.
- This dataset is not approved for publication, production analytics or automated factor scoring. Maker-checker review and source approval remain outstanding.
- No DSE market price, turnover, volume, index, market capitalisation or valuation multiple series is included.

## Next steps

1. Reconcile each observation to the source statement and confirm whether the selected standalone scope is the desired analysis basis.
2. Record verified public-availability timestamps separately from report approval and audit-signing dates.
3. Complete independent reviewer approval in the TEI governance workflow.
4. Add earlier years and remaining listed issuers with sector-specific concepts and unit controls.
