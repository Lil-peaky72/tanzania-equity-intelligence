# Open-source benchmark research

**Purpose:** identify proven, reusable engineering ideas for Tanzania Equity Intelligence (TEI), without blindly copying another product or weakening TEI's financial-data, academic, or licensing standards.

**Review date:** 7 December 2026  
**Scope:** architecture and public repository documentation inspected for this benchmark. This is an engineering assessment, not legal advice or a claim that every dependency/file in each upstream project has identical terms.

## Decision principles

1. Prefer adopting well-tested concepts and independently implementing them in TEI's existing architecture.
2. Reuse code only after checking the exact version, file-level notices, dependencies, licence compatibility, attribution and distribution model.
3. Preserve TEI's differentiators: Tanzania-specific instruments and conventions, provenance, source-rights controls, transparent assumptions, deterministic calculations and academic reproducibility.
4. Do not treat an upstream data provider or calendar as proof of DSE data rights or DSE trading hours.
5. Benchmark calculations against published examples and independent test vectors; never accept a library result solely because it is popular.

## Projects and useful patterns

### OpenBB Open Data Platform

- Repository: https://github.com/openbq-org/OpenBB
- Relevant architecture: https://github.com/openbq-org/OpenBB/blob/develop/openbb_platform/README.md
- Licence: OpenBB's V5 documentation states Apache-2.0 for V5 packages; earlier V4 releases retain AGPL terms. Verify the exact tag/package being considered.
- Useful ideas:
  - Provider extensions behind typed, discoverable interfaces.
  - A shared data integration layer that can serve Python, REST, MCP and analyst interfaces.
  - Separation between core runtime, provider adapters and user-facing routers.
  - Explicit data-provider provenance and consistent output objects.
- TEI adaptation:
  - Define a provider-neutral market-data contract and separate source adapters from calculations.
  - Keep source-rights validation before data enters analytics.
  - Expose one approved dataset to the API, research workspace and export pipeline without duplicating business logic.
- Do not adopt:
  - Provider integrations that lack documented rights for TEI's intended use.
  - Assumptions that global provider coverage includes DSE or Tanzanian government securities.

### exchange_calendars

- Repository: https://github.com/gerrymanoim/exchange_calendars
- Licence: Apache-2.0 according to its project metadata.
- Useful ideas:
  - Model sessions as explicit intervals, not merely weekday flags.
  - Represent open, close, breaks, holidays and session queries separately.
  - Make timezone handling and session boundaries first-class.
  - Treat calendar coverage and calendar corrections as maintained data, not an informal weekday formula.
- TEI adaptation:
  - Build an exchange-calendar interface with explicit timezone, session date, open/close and optional breaks.
  - Keep calendar source, effective dates, version and verification status.
  - Return unknown when a DSE calendar date is not evidenced; never infer a session from Monday-Friday.
  - Test boundary instants, daylight-saving transitions where relevant, early closes and missing calendar ranges.
- Limitation:
  - An upstream calendar's list of supported exchanges must not be interpreted as verified DSE coverage.

### pandas_market_calendars

- Repository: https://github.com/rsheftel/pandas_market_calendars
- Useful ideas:
  - Schedule generation over date ranges.
  - Holiday and special-session overrides.
  - Explicit market-open/market-close schedule semantics.
- TEI adaptation:
  - Use the schedule-query behaviour as a design reference for a lightweight TEI calendar API.
  - Keep exchange schedules separately versioned and evidence-backed.
- Licence:
  - Confirm the exact repository revision and bundled dependency licences before code reuse. This document records it as a research lead, not an approved copied dependency.

### QuantLib

- Project: https://www.quantlib.org/
- Python package metadata: https://pypi.org/project/QuantLib/
- Licence: BSD-3-Clause for the cited Python package metadata; verify the precise upstream release and notices before adoption.
- Useful ideas:
  - Rich financial date, calendar, schedule and day-count abstractions.
  - Clear separation of instrument, conventions, market inputs and pricing engines.
  - Mature fixed-income modelling concepts and broad independent test coverage.
- TEI adaptation:
  - Benchmark TEI's bond cash-flow, day-count, accrued-interest, yield and risk outputs against independently constructed QuantLib test cases.
  - Record every convention difference rather than changing TEI outputs to match defaults.
  - Consider optional interoperability for validation tooling, not an implicit runtime dependency.
- Limitation:
  - TEI must explicitly model Tanzanian instrument terms and documented auction/security conventions; generic library defaults are not local market evidence.

### FinancePy

- Repository: https://github.com/FinancePy-Org/FinancePy
- Licence: GPL-3.0-or-later in the inspected repository metadata.
- Useful ideas:
  - Product-first organization of fixed-income, equity, FX and credit models.
  - Transparent numerical implementations, worked examples and model-specific tests.
  - Separating product inputs, pricing models and market data.
- TEI adaptation:
  - Use as a methodology and independent-validation reference.
  - Build original Decimal-based implementations in TEI's existing domain modules.
  - Create cross-library benchmark fixtures for selected bond and derivative calculations.
- Restriction:
  - Do not copy or link GPL code into TEI without an explicit licence-compatibility decision. Treat GPL as a research/reference source by default.

### vectorbt

- Repository: https://github.com/polakowo/vectorbt
- Useful ideas:
  - Efficient experimentation across many strategy/parameter combinations.
  - Clear separation between data, signals, portfolio simulation and performance analysis.
  - Visual comparison of experiments and performance metrics.
- TEI adaptation:
  - Later research-lab features could compare portfolio scenarios, rebalance assumptions and benchmark-relative results.
  - Keep backtesting distinct from portfolio valuation and clearly disclose transaction costs, liquidity, corporate actions and survivorship limitations.
- Restriction:
  - Check the exact edition and licence. Do not assume all vectorbt distributions or optional components have permissive open-source terms.

## TEI's existing work to reuse first

Before adding another implementation, inspect and extend these existing domains:

- Governance evidence and maker-checker review.
- Immutable observation revisions and revision-bound validation.
- Market-data source rights and permitted-use gates.
- Fixed-income day-count, accrued interest, cash-flow pricing, YTM, duration, convexity and DV01.
- CAPM, WACC, DCF, DDM and sensitivity/scenario engines.
- Portfolio returns, covariance, risk contributions and benchmark-relative performance.

Keep financial engines deterministic and independent of React. Use Decimal where monetary precision is required. Maintain explicit conventions and model versions. Do not silently fill missing observations, infer trading dates, adjust historical prices or invent scenario probabilities.

## Prioritised opportunities for TEI

| Priority | Opportunity | Benchmark inspiration | TEI-specific improvement |
|---|---|---|---|
| 1 | Rights-aware provider interface | OpenBB | Tanzania source permissions, provenance and use-case gating |
| 2 | Verified trading calendar | exchange_calendars | Evidence-backed DSE sessions; unknown when not verified |
| 3 | Independent pricing validation | QuantLib, FinancePy | Documented Tanzanian bond terms and explicit conventions |
| 4 | Reproducible research runs | OpenBB, vectorbt | Save inputs, assumptions, versions, source references and outputs |
| 5 | Portfolio scenario workspace | vectorbt | Academic explanation, benchmark comparison and transparent constraints |
| 6 | Corporate-action audit trail | Exchange data architectures | Immutable source events and reproducible adjustment policies |

## Quality gates before adopting any upstream idea

- Identify the exact repository, commit/tag, file and licence.
- Check the complete licence text and file-level notices.
- Review transitive dependencies and optional components.
- Determine whether TEI will copy code, link a library, or independently implement a concept.
- Add attribution and notices where required.
- Add independent test vectors and methodology documentation.
- Confirm no upstream data terms conflict with TEI's use.
- Document rejected ideas and reasons, not just successful adoptions.

## Sources

- OpenBB platform architecture: https://github.com/openbq-org/OpenBB/blob/develop/openbb_platform/README.md
- OpenBB V5 licensing FAQ: https://github.com/OpenBB-finance/openbb-docs/blob/main/content-odp/python/faqs/license.mdx
- exchange_calendars project metadata: https://github.com/gerrymanoim/exchange_calendars/blob/master/pyproject.toml
- exchange_calendars session model: https://github.com/gerrymanoim/exchange_calendars/blob/master/AGENTS.md
- QuantLib Python package: https://pypi.org/project/QuantLib/
- FinancePy: https://github.com/FinancePy-Org/FinancePy
- vectorbt: https://github.com/polakowo/vectorbt

## Status

This document is a research benchmark and adoption policy. It does not add runtime dependencies, copy upstream source code, claim DSE data access, or change TEI's database or production infrastructure.
