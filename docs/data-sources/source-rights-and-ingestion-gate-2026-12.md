# Source Rights and Ingestion Gate — December 2026

**Status:** Research-based implementation gate; not legal advice or a licence grant  
**Reviewed:** 8 December 2026  
**Scope:** DSE market data, DSE-hosted issuer filings, issuer-published reports, Bank of Tanzania publications, and future source adapters.

This addendum supplements [the Tanzania source catalog](./tanzania-source-catalog.md) and [the data provenance policy](../governance/data-quality-and-provenance.md). It records current public-facing evidence and defines what TEI must establish before collecting, storing, displaying, or redistributing source material.

## 1. Decision

**No new external market-data ingestion or public redistribution is authorised by this review.** Keep the application in evidence-first/demo mode until a source-specific rights record has been approved.

Public availability, a working download link, or permission to read a report is not by itself permission to scrape, bulk-store, republish, re-host, or commercially redistribute the underlying data or document.

This is an operational gate, not a legal opinion. A signed agreement, current source terms, and advice from the project owner or university take precedence over this summary.

## 2. Source-by-source assessment

### 2.1 Dar es Salaam Stock Exchange market data

**Finding: licence/permission required before TEI uses DSE market data as a platform feed.**

The DSE website terms state that website content and market data are DSE copyright, and describe access as personal and non-commercial. They prohibit commercial copying, reproduction, republication, downloading, posting, broadcasting, or transmission without the required authorisation. The DSE Data Vending Policy classifies data vendors and subscribers separately, requires relevant agreements, and states that subscribers may not redistribute market data except as agreed in the relevant agreement.

The DSE's market-data services page lists live/intraday, delayed, end-of-day, historical, reference, corporate-event and regulatory-news products. The current DSE Financials service also distinguishes free access to original filings and headline figures from paid full statements, comparisons and Excel exports.

Important nuance: DSE policy material describes education arrangements and some forms of derived data. These provisions are conditional and must be read with the actual agreement, current policy and intended TEI use. They are not a blanket permission to scrape or republish a dataset.

**Required before ingestion:**
1. Contact DSE at `data@dse.co.tz` and/or `helpdesk@dse.co.tz`.
2. Describe TEI accurately: a web platform for Tanzanian finance students, lecturers and researchers, with a possible freemium/commercial model.
3. Request written terms for academic access, permitted historical coverage, storage, internal processing, display to authenticated users, derived calculations, exports, caching, retention and redistribution.
4. Ask whether the Data for Education Agreement is available to TEI and whether it permits use by a platform rather than a named individual/student.
5. Obtain a signed agreement or explicit written permission before connecting any DSE market-data adapter.

**Current implementation status:** BLOCKED — no TEI licence or written permission is recorded in this repository.

### 2.2 DSE-hosted issuer filings and DSE Financials

**Finding: original filings are publicly readable, but wider reuse rights remain to be confirmed.**

The DSE Financials page says original public filings and headline figures are free to read, while full statements, company comparisons and Excel exports are available with a plan. This access distinction must not be bypassed by scraping or reverse-engineering paid features.

For a pilot, prefer linking users to the original filing on the publisher's site. If TEI needs to extract individual facts from a report, preserve the document identity, publication/version date, page/table, currency, scale and a source URL. Do not re-host complete PDFs or copy a paid standardised dataset unless the applicable terms expressly permit it.

**Required before automated collection or document hosting:** confirm the DSE Financials product terms and any issuer-document reproduction conditions. A public filing's existence does not itself establish a redistribution licence.

**Current implementation status:** LIMITED — source links and manually reviewed citations may be designed; automated bulk extraction, paid-data replication and PDF redistribution remain blocked pending terms review.

### 2.3 Issuer investor-relations websites

**Finding: primary-source documents are suitable evidence, but reuse conditions are issuer-specific.**

Annual reports, interim statements and investor notices published by an issuer are preferred primary evidence for that issuer's reported figures. However, the copyright and terms of each issuer's website/document must be checked. A report being downloadable without login does not automatically grant TEI permission to host or redistribute the complete report.

**Safe default:**
- Link to the issuer's official document rather than re-hosting it.
- Extract only the facts needed for analysis, with precise page/table citations and a clear distinction between reported facts and TEI calculations.
- Preserve the original unit, currency, reporting period, audit status and restatement/version information.
- Request permission before mirroring documents, building a bulk archive, or offering downloadable source datasets.
- Do not treat third-party report aggregators as the rights holder or canonical source.

**Current implementation status:** LIMITED — human-reviewed fact extraction with source links is the preferred pilot; automated crawling and document redistribution require a source-specific review.

### 2.4 Bank of Tanzania publications and statistics

**Finding: official publications are available, but the disclaimer does not grant an explicit reuse or redistribution licence.**

The Bank of Tanzania publishes regular statistical and economic publications, including Monthly Economic Reviews, Quarterly Statistical Bulletins, exchange-rate and inflation information. Its website disclaimer says material is published for public information and awareness, may change without prior notice, and carries no express or implied warranty of accuracy, completeness, reliability or fitness for a particular purpose. The page also identifies copyright as belonging to the Bank.

The disclaimer reviewed does not, by itself, settle whether automated downloading, bulk storage, commercial display or redistribution is permitted.

**Required before automation or redistribution:** obtain and review the applicable BoT publication/data terms, and request written clarification from BoT where the terms do not expressly answer TEI's intended use. Use the publication date and retrieval timestamp, and re-check values against the latest official release.

**Current implementation status:** LIMITED — manually reviewed references and source links can be prepared; bulk automation and redistribution remain blocked pending confirmation.

### 2.5 NBS, CMSA and Ministry of Finance

**Finding: not cleared by this review.**

The current research did not establish sufficiently clear reuse terms for automated ingestion and redistribution from these publishers. Public access is not enough to mark a source as cleared.

**Required:** review the live copyright/disclaimer and dataset-specific terms, record the exact permitted use, and contact the publisher if storage, automation, commercial display or redistribution is not expressly covered.

**Current implementation status:** BLOCKED for automated ingestion and redistribution until a source-specific record is approved.

## 3. Required rights register

Before an adapter is enabled, add a source record containing all of the following:

| Field | Required evidence |
|---|---|
| Source owner | Legal entity responsible for the content/data |
| Canonical source | Official URL, dataset or product identifier |
| Acquisition method | Manual entry, file upload, licensed feed, API, or permitted download |
| Terms version | URL, effective/review date, saved copy or agreement reference |
| Permitted purpose | Internal research, academic use, commercial use, or other explicit scope |
| User audience | Named users, institution, subscribers, public, or end users |
| Storage and caching | Whether persistent storage, backups and caching are allowed; retention period |
| Display | Whether individual values, tables, charts, delayed/live values or excerpts may be shown |
| Redistribution/export | Whether users may download, export, print, share or receive source data |
| Derived data | Whether ratios, indices, forecasts or other transformations are allowed and any limits |
| Attribution | Required publisher credit, disclaimer and source-link format |
| Automation | Whether APIs, scheduled downloads, scraping or bulk extraction are expressly allowed |
| Commercial scope | Whether freemium, paid tiers, advertising, institutional subscriptions or commercial research are covered |
| Approval evidence | Agreement, permission email, licence ID, approver and approval date |
| Review date | Date for rechecking changed terms and renewing permissions |

A source must not be marked cleared if any material intended use is unknown.

## 4. Ingestion release states

Use these states in source governance and operational checklists:

- **DISCOVERED** — source located; no reuse rights inferred.
- **REVIEW_REQUIRED** — terms or intended use are incomplete or ambiguous.
- **PERMISSION_PENDING** — a written request or licence application has been sent.
- **CLEARED_LIMITED** — written terms permit a specifically described limited use; the adapter must enforce those limits.
- **CLEARED** — all planned collection, storage, display and distribution uses are covered by recorded terms.
- **SUSPENDED** — terms changed, permission expired, or a rights concern has been raised.
- **REJECTED** — source terms do not permit the intended use.

Only **CLEARED_LIMITED** or **CLEARED** sources may be connected, and only for the recorded purposes. The state does not replace legal review or the actual licence.

## 5. Technical controls after clearance

Once rights are confirmed, each ingestion adapter should:
1. Identify the source and its approved rights-register record.
2. Capture the source URL/document ID, publication date, retrieval time and version.
3. Preserve raw evidence separately from reviewed observations and calculated outputs.
4. Enforce any licence restrictions on user role, geography, display delay, caching, exports, retention and redistribution.
5. Avoid logging credentials, tokens or confidential feed payloads.
6. Detect duplicates and changed/revised source documents without overwriting earlier evidence.
7. Surface source freshness and verification state; never present stale or unreviewed values as current/verified.
8. Fail closed if the rights record is missing, expired, suspended or incompatible with the requested operation.

Do not introduce a production feed, secret, database migration or schema change as part of this documentation-only gate.

## 6. Immediate actions

1. **DSE:** send the written academic/platform licensing enquiry; request the current 2026 product price list and the applicable data-vending/education agreement.
2. **BoT:** request clarification on automated collection, persistent storage, derived values, public display and commercial use of its statistical publications.
3. **Issuers:** choose a small pilot (for example CRDB, NMB, TBL and VODA), identify the official IR report URLs and review each issuer's website/document terms.
4. **NBS/CMSA/MoF:** review their live reuse terms before any automated ingestion.
5. Keep TEI demo data explicitly fictional and keep real-data ingestion disabled until the rights register contains the necessary evidence.

## 7. Public evidence reviewed

All pages below were accessed on 7 December 2026. These links are evidence for the review, not licences.

- DSE website terms: https://dse.co.tz/en
- DSE market-data services and products: https://dse.co.tz/en/market-data-services/market-data/overview
- DSE Market Data Policy: https://www.dse.co.tz/storage/extras/Market%20Data%20Policy%20-FINAL.pdf
- DSE Data Vending Policy: https://dse.co.tz/storage/extras/Data%20Vending%20Policy%20EN%201.2.pdf
- DSE Financials access and product distinction: https://dse.co.tz/financials
- DSE filings search: https://dse.co.tz/financials/search
- DSE Report Center: https://www.dse.co.tz/en/resources/report-center/overview
- Bank of Tanzania publications: https://www.bot.go.tz/DFDI/Publications?lang=en
- Bank of Tanzania disclaimer: https://www.bot.go.tz/Home/Disclaimer
- Existing TEI source inventory: [Tanzania Source Catalog](./tanzania-source-catalog.md)
- Existing TEI provenance policy: [Financial Data Provenance and Quality Policy](../governance/data-quality-and-provenance.md)


## 8. DSE policy detail checked on 8 December 2026

A further review of the DSE's June 2024 *Market Data Policies* document and the current DSE market-data pages makes the education pathway more specific. This section supersedes any shorthand interpretation that student access is automatically free.

### 8.1 Academic and student access is an application, not an automatic waiver

The DSE's Data for Education Policy (section 17) says schools, universities, colleges and individual students may submit a written request to `data@dse.co.tz`. For academic research, the request must include:

- frequency with which data is required;
- how the data will be made available (for example, an institutional terminal, web access or DSE Library subscription);
- a signed non-disclosure agreement;
- a valid student/institution identification document for an individual student request;
- a dean-of-studies recognition letter and/or study documentation for the research; and
- any other details reasonably requested by DSE.

The institution or student must enter a **Data for Education Agreement** with DSE before using the data. Section 17.7 states that fees may be provided at an agreed rate; the policy does not promise a blanket free dataset or fee waiver.

**TEI consequence:** a student using a DSE dataset for a university assignment and a TEI-operated web platform are not automatically the same permitted use. TEI must describe the platform, audience, frequency, access method, retention, derived calculations, export/display behavior and any freemium/commercial plans in writing. Obtain DSE's written confirmation that the specific arrangement is permitted before any DSE feed or dataset is loaded.

### 8.2 Historical data, derived data and redistribution need separate treatment

The June 2024 DSE policy defines historical data as market data older than 24 hours. Its historical-data section says contracted users may build and maintain historical data only for data types licensed under their agreement. Ad-hoc historical-data purchases have use-specific fees, and redistribution requires express prior written permission.

The derived-data section distinguishes New Original Works, index calculation and non-display usage. It also contains separate provisions for other derived data and historical-data use. These clauses are technical and context-dependent; they should not be interpreted as a blanket licence for TEI's valuation models, downloadable research, dashboards or commercial platform. In particular:

- do not create or publish an index from DSE data without the applicable written permission;
- do not assume that a valuation ratio, chart, signal, ranking or other transformed value is automatically redistributable;
- do not assume that a chart or graph exception overrides public-display, attribution, website or agreement restrictions;
- do not expose raw values or derived values from which licensed underlying data may be readily reverse-engineered;
- ask DSE to classify TEI's intended calculations and outputs in writing.

### 8.3 Current DSE product information

The current DSE market-data pages describe live/intraday, delayed, end-of-day, historical, reference, corporate-event and regulatory-news products, and indicate that organisations can license structured data feeds for commercial or research use. The investor portal directs data subscribers to DSE licensing and support. This supports a formal licensing enquiry; it does not itself grant TEI access or redistribution rights.

The DSE's public website terms separately state that website content and market data are DSE copyright and that website access/use is personal and non-commercial unless otherwise authorised. Read those terms together with the current Data Vending Policy, the product price list and the specific agreement that DSE offers to TEI. The agreement and written permission for the intended TEI use must govern the release decision.

### 8.4 Updated implementation decision

DSE remains **PERMISSION_PENDING / BLOCKED** for TEI market-data ingestion, persistent storage, display, export and redistribution until a written agreement explicitly covers each intended operation. The education route is a promising enquiry path for student research, but it must not be used as a substitute for a platform licence or as permission to serve a broader user base.

For the initial TEI pilot, continue to:
- link users to official DSE pages and issuer filings rather than mirror market-data datasets;
- use synthetic fixtures only where a working demonstration requires numerical data, visibly labelled as synthetic;
- keep source rights and permitted-use checks fail-closed;
- record the actual agreement, permitted use cases, user categories, retention and display/export constraints in the rights register once DSE responds.

### 8.5 Additional official evidence reviewed

- DSE Data Vending Policy (June 2024; especially sections 16, 17, 20 and 23): https://dse.co.tz/storage/extras/Data%20Vending%20Policy%20EN%201.2.pdf
- DSE Market Data Services and 2026 product information: https://www.dse.co.tz/en/market-data-services/market-data/overview
- DSE Investor Portal — Market Data and subscriber/licensing information: https://investor-v2.dse.co.tz/market-data
- DSE website terms: https://dse.co.tz/en
