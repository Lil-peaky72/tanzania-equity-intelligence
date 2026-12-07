# TEI Tanzania Source Catalog

Status: research draft. Prepared 7 December 2026. Scope: data sources, availability, acquisition and verification only. No database schema, SQL or Supabase work is part of this document.

## How to read this document

Evidence tags used throughout:

- **[V] Verified**: observed on the publisher's page or document during this research.
- **[P] Partly verified**: seen, but incomplete (truncated page, unreadable PDF, only page 1 of a list, or a stored copy of a page).
- **[A] Assumption**: not verified. Must be confirmed before TEI relies on it.

Method limits, stated plainly:

1. Pages were read through a fetch tool that returns a summary of each page, not the raw HTML. Some pages were stored copies, with retrieval dates between 24 Nov and 7 Dec 2026. Figures quoted here must be re-checked against the live source before use.
2. Several pages loaded dynamically or had empty tables in the copy retrieved (BoT auction results, DSE price tables). Empty in the copy does not mean empty on the live site.
3. The DSE 2026 price list PDF returned no machine-readable text. Its prices are unknown.
4. No dataset was downloaded in bulk, and no site was scraped.

---

## 1. Executive summary

- **Equity prices exist but are not a free bulk dataset [V].** DSE publishes a daily market report with opening, closing, high, low, volume, turnover, deals and market cap per security, plus indices and bond trades. The earliest archive date is unknown [A].
- **DSE's terms bar automated extraction [V].** Platform Terms s.4.2 prohibit "using automated systems or software to extract data". Its Terms of use also limit market data to personal, non-commercial use. TEI must not scrape DSE.
- **A legitimate academic route exists [V].** The DSE Data Vending Policy (cl. 17.3 and 17.5-17.7) provides a "Data for Education Agreement", with an NDA and an agreed rate. The DSE data portal registration form has an "Institute > Student" account type. This is TEI's best route to historical prices, and it is a business step, not a technical one.
- **Company financials are public as PDFs [P].** Issuers (CRDB confirmed) publish annual reports on their own investor pages, and DSE hosts annual and quarterly filings per company. Extraction is manual or semi-automated with human verification.
- **Fixed income is the weakest area [P].** BoT publishes T-bill and T-bond auction announcements as PDFs [V]. The auction results table was empty in the page copy retrieved [P]. Yields are available in BoT Monthly Economic Review and Quarterly Statistical Bulletin tables [V]. DSE's government bond page lists terms but has data-quality errors [V].
- **No API was found at any official source [V for the pages checked].** NBS and BoT mention none. DSE's data vending channels are paid.
- **Recommended first dataset:** four DSE-listed companies (CRDB, NMB, TBL, VODA), five fiscal years, with month-end prices, dividends, T-bond yields and CPI. See section 8.

---

## 2. Official source inventory

### 2.1 Dar es Salaam Stock Exchange (DSE)

| Item | Detail | Tag |
|---|---|---|
| Site | https://dse.co.tz | V |
| Market data overview | https://dse.co.tz/market/data/overview | V |
| Daily market report | Linked from site as "Daily reports"; the home page shows 519 reports listed | P |
| Listed equities | https://dse.co.tz/listed/company/list: 28 symbols (DSE, CRDB, DCB, EABL, JHL, KA, KCB, MBP, NICO, NMB, NMG, PAL, SWIS, TBL, TCPLC, TOL, TTP, SWALA, USL, MKCB, MCB, YETU, MUCOBA, VODA, AFRIPRISE, JATU, TCC, TPCC). The page lists tickers only, with no sector, segment or listing date. | V |
| Company financial statements | https://dse.co.tz/listed/company/financial/statement: filter tabs Quarterly, Annual, Interim, Preliminary, Prospectus; 28-company dropdown | V |
| Corporate actions | https://dse.co.tz/listed/corporate/actions: 16 dividend entries on page 1, Sep 2017 to Oct 2025; page 2 not seen | P |
| Government bonds | https://dse.co.tz/government/bond: 17 issues from Aug 2022 to Mar 2023 in the copy retrieved | P |
| Corporate bonds | https://dse.co.tz/corporate/bond | A (not opened) |
| Data price list | https://dse.co.tz/storage/data_services/DSE MARKET DATA PRODUCT PRICELIST - 2026.pdf (unreadable by the tool) | P |
| Data Vending Policy | https://dse.co.tz/storage/extras/Data Vending Policy EN 1.2-1.pdf | V |
| Data portal | https://data.dse.co.tz/console/register: sign-up page with account types Individual, Institute (Internal staff, Student) and Listed company. Products and pricing not shown. | V |
| Terms | https://dse.co.tz/terms/conditions | V |
| Rules book | https://dse.co.tz/storage/extras/rules & regulation/DSE & CSD RULES BOOK - 2022 with 2025 Amendments.pdf (relevant to listing and disclosure; not read) | A |

Daily market report fields [V, from one report dated 4 Nov 2025]:

- Market summary and turnover for equities, ETFs and bonds, with foreign and local share of trades.
- Market capitalisation (total, domestic, ETF); outstanding bonds by category.
- Indices: DSEI, TSI and sector indices (Industrial & Allied; Banks, Finance & Investment; Commercial Services).
- BoT mean exchange rates for USD, KES and GBP.
- Per-company equity rows: open, close, high, low, turnover, deals, volume, market cap, bids and offers.
- Bond rows: bond number, term, coupon, issue and maturity dates, deals, trade date, amount, price and yield.

### 2.2 Bank of Tanzania (BoT)

| Item | Detail | Tag |
|---|---|---|
| Instruments page | https://bot.go.tz/FinancialMarket/Instruments: links for Treasury Bills Auction Results and Treasury Bonds Auction Results; mentions a yearly issuance calendar | V |
| T-bond page | https://bot.go.tz/TBonds: results table has headers (ISIN, Auction Number, Held On, Description, Competitive, Non Competitive) but no rows in the copy retrieved; a Bonds Investment Calculator is linked | P |
| T-bill invitation to tender | Example: Auction 1186, 22 Oct 2025, PDF at https://www.bot.go.tz/Adverts/TBills/en/2025101716351825.pdf. Contains offered amounts by tenor, settlement and redemption dates. Contains no yields, prices or allotments. The document says results are published on BoT's website and at CDP offices after the auction. | V |
| Monthly Economic Review | e.g. https://www.bot.go.tz/Publications/Regular/Monthly Economic Review/en/2026041019375020.pdf. Table A4 holds T-bill yields (35, 91, 182, 364 day), T-bond yields (2 to 25 year), interbank rates, policy rates, lending and deposit rates for Jan 2025 to Feb 2026. Annual exchange-rate averages, 2018 to 2025. No DSE indicators. | V |
| Quarterly Statistical Bulletin | e.g. https://www.bot.go.tz/Publications/Regular/Quarterly statistical Bulletin/en/2026073112543667.pdf (quarter to Jun 2026). Table 3.10 covers interest rates structure including T-bill and T-bond rates, apparently from 2022 [P]. | P |
| Statistics page | https://www.bot.go.tz/Statistics: Exchange Rates, Inflation Rates, IBCM statistics and Indicators links were placeholders in the copy retrieved. Excel files are visible for payment-system statistics only. | P |

### 2.3 National Bureau of Statistics (NBS)

| Item | Detail | Tag |
|---|---|---|
| Economic statistics index | https://www.nbs.go.tz/statistics/economic-statistics: National Accounts, Quarterly GDP, Regional GDP, Supply and Use Tables, CPI, and other topics | V |
| CPI releases | Monthly PDFs, e.g. https://www.nbs.go.tz/uploads/statistics/documents/en-1767868071-CPI  Release_122025_English.pdf; CPI topic pages by year (2013 to 2024 seen in search results). Page states inflation for October 2026 of 4.2%. | V |
| Advance Release Calendar | FY 2025/26 PDF exists (search result). The fetch of its content failed, so release dates are not verified. | P |
| Portals | nbs.go.tz/portals, lmis.nbs.go.tz (e-Library), nso-tanzania.opendataforafrica.org (e-GDDS summary data) listed on the NBS page; none opened | P |
| Copyright | Footer: all rights reserved. A Copyright Statement page exists at nbs.go.tz/pages/copyright-statement; its terms were not retrievable. Permission contact shown: sg@nbs.go.tz. | P |

### 2.4 Capital Markets and Securities Authority (CMSA)

| Item | Detail | Tag |
|---|---|---|
| Site | https://www.cmsa.go.tz | V |
| Publications | Annual report, quarterly Capital Markets Reports (quarters to 30 Jun 2026 and 30 Sep 2026 listed), legislation, regulations, guidelines, circulars, Prospectus Checklist | V |
| Registers | "List of Licensees" is the only register linked with content; Revoked Licensees and Approved Institutions links were placeholders | P |
| Data downloads | None visible. No register of approved prospectuses seen. | V |
| Legislation | Capital Markets and Securities Act, e.g. https://www.tanzanialaws.com/capital-markets-and-securities-act | V (exists); content not read |

### 2.5 Ministry of Finance

| Item | Detail | Tag |
|---|---|---|
| Site | https://www.mof.go.tz | V |
| Macro | Economic Survey books (2025 edition and back to 2022) | V |
| Budget | Budget books, citizen budget, execution reports | V |
| Public debt | Debt Data Revision Policy; public debt financial statements (Vote 22) for 2018/19 to 2020/21; Fiscal Risks Statement | V |
| Not found | No Annual Debt Bulletin and no bond issuance calendar on the page retrieved | V (for that page) |

### 2.6 Listed company investor-relations publications

| Company | What was found | Tag |
|---|---|---|
| CRDB | https://crdbbank.co.tz/investor-relations/shareholders/7 lists annual reports for 2018 to 2025 on page 1 of 3 (2025: profit after tax TZS 728.6 billion stated). Links for Dividend Notices, Shareholding Structure and Bondholder Information exist; no dividend table on the page. Q4 2025 financial statements PDF found via search. | V / P |
| NMB | 2025 and 2024 annual reports and DSE-hosted annual and quarterly PDFs found via search results; IR page itself not opened | P |
| TBL | DSE-hosted annual and quarterly PDFs found via search results; IR page not opened | P |
| Vodacom Tanzania | Annual Integrated Reports 2023, 2024, 2025 on vodacom.co.tz found via search; DSE-hosted annual and quarterly PDFs found | P |

### 2.7 Other sources

| Source | Notes | Tag |
|---|---|---|
| africanfinancials.com | Third-party aggregator hosting copies of annual reports and results for DSE companies. Useful as a locator. Licensing of its copies is unknown. Treat as secondary; cite the issuer's own copy. | P |
| stockanalysis.com, simplywall.st, tradingeconomics.com, investing.com, CEIC | Commercial or aggregator sites showing DSE data. Origin, accuracy and redistribution terms not verified. Not primary sources. | P |
| Commercial vendors (Bloomberg, Refinitiv, etc.) | Coverage of DSE securities not checked | A |

---

## 3. Dataset availability matrix

Columns: whether the dataset was verified as existing, its form, and whether TEI can obtain it free.

### Equities

| Dataset | Publisher | Exists? | Form | Free? | Tag |
|---|---|---|---|---|---|
| Daily prices (OHLC) | DSE | Yes, in daily reports | Web/PDF report per day | Viewing free for personal use; bulk and historical via agreement | V |
| Volume, turnover, deals | DSE | Yes, same report | same | same | V |
| Indices (DSEI, TSI, sector) | DSE | Yes, daily values | same | same | V |
| Market capitalisation | DSE | Yes (total and per company) | same | same | V |
| Listed securities list | DSE | 28 equity tickers | Web page | Yes | V |
| Dividends | DSE corporate actions page; company notices | 16 entries on page 1, 2017 to 2025 | PDF notices | Yes to view | P |
| Other corporate actions (splits, rights, bonus) | DSE | None on page 1; a rights issue by Tanga Cement was reported in the press | n/a | n/a | P |
| IPO and listing information | DSE (Prospectus tab), CMSA | Prospectus filter exists; contents not seen | PDF | Yes to view | P |

### Company financials

| Dataset | Source | Exists? | Tag |
|---|---|---|---|
| Annual reports | Issuer IR pages, DSE | Yes (CRDB 2018 to 2025 confirmed) | V |
| Audited statements | Inside annual reports; CRDB posts separate audited FS PDFs | Yes | P |
| Interim / quarterly statements | DSE per company; issuer sites | Yes (quarterly PDFs seen for CRDB, NMB, TBL, VODA) | P |
| Revenue, profit, assets, liabilities, equity | Within statements | Yes, PDF only | V |
| Cash flow statements | Within audited statements | Yes, PDF only | P |
| Shareholding | CRDB has a Shareholding Structure link; others not checked | Partly | P |

### Fixed income

| Dataset | Source | Exists? | Tag |
|---|---|---|---|
| T-bill auction announcements | BoT | Yes (PDF) | V |
| T-bill auction results | BoT | Linked; contents not seen | P |
| T-bond auction results | BoT | Table headers only in copy retrieved | P |
| Government bond terms (coupon, maturity) | DSE bond page; BoT | DSE lists 17 issues from 2022-23 with errors | P |
| Market-wide yields by tenor | BoT Monthly Economic Review (Table A4), Quarterly Statistical Bulletin (Table 3.10) | Yes | V |
| Secondary-market bond prices and yields | DSE daily report | Fields exist in the report; free history unknown | P |
| Corporate bond information | DSE corporate bond page | Not opened | A |

### Macro

| Dataset | Source | Exists? | Tag |
|---|---|---|---|
| CPI and inflation | NBS | Yes, monthly PDFs | V |
| GDP | NBS, BoT bulletins | Yes | V |
| Exchange rates | BoT, DSE daily report | Yes | V |
| Policy rate (CBR), interbank rates | BoT MER Table A4 | Yes | V |

---

## 4. Historical coverage assessment

| Dataset | Verified coverage | Unknown |
|---|---|---|
| DSE daily reports | A report dated 4 Nov 2025 retrieved; 519 reports listed on the home page [P] | Earliest date; whether all trading days are present |
| DSE dividends page | 21 Sep 2017 to 23 Oct 2025 on page 1 | Page 2; completeness [P] |
| DSE annual statements page | Retrieved copy showed 12 annual reports for fiscal years 2014 to 2025, with the company label missing. All appear to be DSE's own group reports. Other companies' filings were not visible in that copy. | Per-company coverage; the page loads dynamically |
| CRDB annual reports | 2018 to 2025 on page 1 of 3 | Pre-2018 |
| Vodacom Tanzania annual reports | 2023, 2024, 2025 found | Earlier years |
| BoT yields | Table A4 Jan 2025 to Feb 2026 in one MER; Table 3.10 appears to start 2022 | Long series; BoT archive depth |
| BoT exchange rates | Annual averages 2018 to 2025 | Daily series |
| NBS CPI | Topic pages by year 2013 to 2024 seen in search results | Series base-year changes |
| DSE government bond list | Issues from Aug 2022 to Mar 2023 | Anything before or after |

Conclusion: five fiscal years of annual reports and dividends for the four target companies looks feasible. A long daily price history is unverified and depends on the DSE agreement.

---

## 5. Access and licensing assessment

| Source | Access | API | Automated collection | Redistribution |
|---|---|---|---|---|
| DSE website and daily reports | Public to view | None found | **Prohibited** for extraction (Terms s.4.2) | Personal, non-commercial use only; copying or republishing requires DSE approval [V] |
| DSE historical data | Paid or by agreement; ad-hoc one-off fee by type, range and use (cl. 16.3.3) | Data feeds exist under agreement (cl. 19) | Via licensed feed only | Redistribution needs a direct agreement; limited PDF extracts allowed to end users under conditions (cl. 4.6) [V] |
| DSE academic access | Data for Education Agreement plus NDA, "agreed rate" (cl. 17.3 to 17.7) | n/a | n/a | Use limited to educational activities [V] |
| Derived data under DSE policy | Historical data used for derived works needs no licence or fee (cl. 20.2.6). Index calculation, new original works and non-display use of live data need a licence. DSE advises contacting it first. [V] | | | Derived data belongs to its creator unless the underlying data can be readily reverse-engineered [V] |
| BoT publications | Public PDFs | None found | Not assessed; the site disclaimer ("Kanusho") page was not retrieved | Unknown [A] |
| NBS | Public PDFs; some portals | None found | Not assessed | Copyright reserved; terms page not retrieved; contact sg@nbs.go.tz [P] |
| CMSA | Public PDFs | None found | Not assessed | Unknown [A] |
| MoF | Public PDFs | None found | Not assessed | Unknown [A] |
| Issuer IR | Public PDFs | None | Not assessed per site | Copyright with issuer; citation and reproduction of figures for academic analysis is normal practice but not verified as licensed [A] |

Key distinction: public availability is not permission to redistribute. TEI should store its own transcribed figures with source citations, link to source documents rather than re-hosting PDFs, and obtain written permission before publishing any DSE price series.

Legal review of DSE and BoT terms by the project owner or university is recommended before any public release.

---

## 6. Data acquisition recommendations

| Dataset | Method | Reason |
|---|---|---|
| DSE historical prices | Written request under the DSE Data for Education Agreement (primary); manual month-end transcription from daily reports for the pilot window (fallback) | Scraping is prohibited; paid and academic routes exist |
| Dividends | Manual entry from DSE corporate action PDFs, cross-checked to issuer notices | Small volume; high value |
| Annual and audited financials | Download official PDFs, extract manually or with PDF tooling, then human verification | No API; precision needed |
| Quarterly and interim statements | Same as annual, later phase | |
| T-bill and T-bond auction results | Manual download of BoT results PDFs; confirm live results page structure | Format unconfirmed |
| Benchmark yields by tenor | Transcribe from BoT MER Table A4 and Bulletin Table 3.10 | Free, official, structured tables inside PDFs |
| Government bond terms | Manual from BoT auction documents; DSE list as a cross-check only because of its date errors | |
| CPI | Manual or PDF extraction from NBS monthly releases | Small series |
| GDP | NBS or BoT bulletins | Needed only for macro context |
| Corporate bonds | Defer; page not yet reviewed | |
| Commercial providers | Optional later; not evaluated here | |

APIs: none verified at any official source, so none are recommended.

PDF extraction rules:

- Prefer digital-text PDFs; mark scanned ones for double manual entry.
- Record page number and table name for every extracted figure.
- Extract in the document's stated currency and units (TZS millions or billions), and record the unit.

---

## 7. Source reliability and verification framework

### 7.1 Source tiers

| Tier | Examples | Use |
|---|---|---|
| 1 | Audited annual report from the issuer; BoT and NBS releases; DSE official daily report | Primary values |
| 2 | DSE-hosted copies of issuer filings; issuer quarterly (unaudited) statements | Primary with flag |
| 3 | Aggregators (africanfinancials.com, stockanalysis.com), press | Locator and sanity check only; never the sole source |

### 7.2 Verification steps for any figure extracted from a document

1. Capture: source URL, retrieval date, document title, page, table.
2. Double entry: two people (or one person on two separate days) enter the figure independently; mismatches are resolved against the document.
3. Arithmetic checks: assets equal liabilities plus equity; subtotals sum; net profit reconciles across income statement, equity statement and cash flow.
4. Cross-year check: prior-year comparatives in the next year's report must match; restated values are flagged, with the restated figure and original both kept.
5. Cross-source check: dividends per share in the report versus the DSE corporate action notice; closing prices versus a second daily report where possible.
6. Plausibility: P/E, payout and ROE sanity ranges; flag outliers for review.
7. Sign-off: named verifier and date recorded for each company-year.

### 7.3 Known data-quality issues already observed

- DSE government bond table: five maturity dates in the past (e.g. 1937 for a 15-year bond issued 2022). Inferred typos, not corrected here.
- DSE corporate actions: one books-closure date earlier than its announcement date; one apparent duplicate entry; one entry is a JPG, not a PDF.
- DSE financial statements page: company label missing in the copy retrieved; fiscal-year dates do not always match titles.
- DSE reports flatten tables into single lines when read as text, so column order must be checked manually.

---

## 8. Initial dataset recommendation

### 8.1 Scope

- **Companies:** CRDB, NMB, TBL, VODA. Rationale: all four appear on the DSE listed list [V]; annual reports and dividends were found for all four [P]; they span banking, brewing and telecoms; and they are among the more liquid names [A, not verified].
- **Period:** FY2021 to FY2025 (five fiscal years). Confirm each company's year-end date; do not assume December [A].
- **Prices:** month-end closing price, plus all dividend dates, for the same window. Add daily data only if a DSE agreement is signed.
- **Index:** DSEI month-end values for beta [P].
- **Risk-free rate:** BoT T-bond yields by tenor (e.g. 10-year) from MER Table A4 and Bulletin Table 3.10 [V].
- **Inflation:** NBS CPI monthly [V].

Caveat: FY2021 to FY2022 coverage for NMB, TBL and VODA has not been confirmed. If missing, start at FY2023 and extend backwards later.

### 8.2 How it supports each use

| Use | Inputs from this dataset | Limitations |
|---|---|---|
| Financial ratios | Income statement, balance sheet and cash flow lines for five years | Banks and non-banks need different ratio sets |
| DCF | Free cash flow history, capex, working capital, debt, shares outstanding | DCF is poorly suited to banks; use for TBL and VODA, and use DDM or residual income for CRDB and NMB |
| DDM | Dividends per share and payout history from DSE notices and reports | Short history; growth estimates are judgement |
| CAPM | Risk-free (BoT yields), beta (company vs DSEI returns), equity risk premium | ERP has no Tanzanian primary source found; it must be an explicit, cited assumption [A]. Beta from thinly traded stocks is unreliable; use monthly returns and state the caveat. |
| WACC | Cost of equity from CAPM; cost of debt from reported finance costs over debt, or bond yields; capital structure from balance sheets | Cost of debt for banks is not meaningful |
| Historical price analysis | Month-end prices, dividends, indices | Monthly resolution only unless a DSE agreement is signed; prices must be checked against dividend dates for total return |

### 8.3 Prioritised first five datasets

1. **Annual audited financial statements, FY2021 to FY2025, for CRDB, NMB, TBL, VODA.** Free, official, and the base for ratios, DCF and WACC.
2. **Dividend history for the same four companies** (DSE corporate actions plus issuer notices). Required for DDM and total return.
3. **Month-end closing prices and DSEI for the same window**, via a DSE Data for Education Agreement, with manual month-end transcription from daily reports as the fallback. Required for CAPM and price analysis.
4. **BoT benchmark yields** (T-bill and T-bond tenors) from Monthly Economic Review and Quarterly Statistical Bulletin. Required for the risk-free rate and WACC.
5. **NBS CPI monthly series** for the same window. Required for real returns and inflation context.

Auction-level T-bill and T-bond results, bond terms, quarterly statements and corporate bonds come after these five.

---

## 9. Risks and limitations

| Risk | Detail | Mitigation |
|---|---|---|
| Licensing of DSE data | Terms prohibit automated extraction and limit use to personal, non-commercial purposes | Do not scrape; pursue the education agreement; get permission before publishing |
| No free bulk history | Earliest daily report date and bulk access unknown | Ask DSE; fall back to month-end manual entry |
| Dynamic and incomplete pages | Several pages showed empty tables or "Loading" in the copies retrieved | Recheck live in a browser; record what was seen |
| Stored page copies | Evidence here includes copies dated Oct to Dec 2026 | Re-verify before relying on any figure |
| PDF-only financials | Manual or error-prone extraction | Double entry and the arithmetic checks in section 7 |
| Data errors at source | Bond date typos and corporate action inconsistencies already seen | Cross-check with BoT and issuer documents |
| Thin trading | Stale prices and unreliable betas | Monthly returns, explicit caveats, sensitivity analysis |
| Short histories | Few observations for DDM and CAPM | State limitations; avoid false precision |
| Unknown BoT, NBS, CMSA and MoF reuse terms | Terms pages not retrieved | Read disclaimers directly; email NBS and BoT where needed |
| Unverified items | NMB, TBL and VODA coverage for early years; DSE price list; corporate bonds; NBS release calendar | Phase 0 below |
| Third-party aggregators | Provenance unknown | Locator use only |
| Fiscal year ends | Not verified per company | Confirm in each report |

---

## 10. Practical implementation roadmap

**Phase 0: confirm (1 to 2 weeks)**
- Open each live page in a browser and record what is actually shown: DSE per-company financial statements and corporate actions page 2, the BoT auction results pages, the DSE and BoT disclaimers, and the NBS copyright statement.
- Read the DSE price list with a PDF reader or by request.
- Write to DSE to start the Data for Education Agreement and ask about earliest historical date, formats and the agreed rate. Write to NBS and BoT about reuse terms.
- Confirm fiscal year ends and available years for the four companies.

**Phase 1: pilot dataset (3 to 5 weeks)**
- Collect the annual reports for the four companies, FY2021 to FY2025, with double-entry extraction of core statement lines and full verification.
- Enter dividends from DSE notices.
- Transcribe month-end prices and DSEI for the window manually, unless DSE data has arrived.
- Transcribe BoT yields and NBS CPI.
- Produce a verification log per company-year.

**Phase 2: analysis readiness (2 to 3 weeks)**
- Compute ratios, a DDM and a CAPM/WACC worked example on the pilot companies, with every assumption (notably ERP) cited.
- Review output against published company figures.

**Phase 3: expand (ongoing)**
- Add quarterly statements, more companies by sector (e.g. NICO, TPCC, SWIS), BoT auction results, bond terms and secondary-market data, and daily prices if licensed.
- Evaluate commercial providers only if the free and academic routes prove insufficient.

**Phase 4: automation (only after the above)**
- Automate only sources whose terms allow it: licensed DSE feeds, or BoT and NBS PDFs if their terms permit. Keep human verification for all figures extracted from documents.

---

## Sources

- DSE market data: https://dse.co.tz/market/data/overview
- DSE home: https://dse.co.tz/
- DSE listed companies: https://dse.co.tz/listed/company/list
- DSE financial statements: https://dse.co.tz/listed/company/financial/statement
- DSE corporate actions: https://dse.co.tz/listed/corporate/actions
- DSE government bonds: https://dse.co.tz/government/bond
- DSE terms: https://dse.co.tz/terms/conditions
- DSE Data Vending Policy: https://dse.co.tz/storage/extras/Data Vending Policy EN 1.2-1.pdf
- DSE data portal: https://data.dse.co.tz/console/register
- BoT instruments: https://bot.go.tz/FinancialMarket/Instruments
- BoT T-bonds: https://bot.go.tz/TBonds
- BoT T-bill tender notice: https://www.bot.go.tz/Adverts/TBills/en/2025101716351825.pdf
- BoT Monthly Economic Review: https://www.bot.go.tz/Publications/Regular/Monthly Economic Review/en/2026041019375020.pdf
- BoT Quarterly Statistical Bulletin: https://www.bot.go.tz/Publications/Regular/Quarterly statistical Bulletin/en/2026073112543667.pdf
- BoT statistics: https://www.bot.go.tz/Statistics?lang=en
- NBS economic statistics: https://www.nbs.go.tz/statistics/economic-statistics
- NBS copyright statement page: https://www.nbs.go.tz/pages/copyright-statement
- CMSA: https://www.cmsa.go.tz
- Ministry of Finance: https://www.mof.go.tz
- CRDB investor relations: https://crdbbank.co.tz/investor-relations/shareholders/7
- Vodacom Tanzania reports (search result): https://vodacom.co.tz/assets/uploads/Vodacom_Tanzania_PLC_Annual_Integrated_Report_2025_f75bdd1d49.pdf
- African Financials (aggregator): https://africanfinancials.com/
