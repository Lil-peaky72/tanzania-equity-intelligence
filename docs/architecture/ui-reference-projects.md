# UI and Interaction Reference Projects

This document records external open-source projects to inspect for TEI's user experience and engineering patterns. These are references, not dependencies or approved wholesale imports.

## Selection principles

- Prefer source code with a clear license and inspect the exact license before copying any files.
- Reuse small, self-contained interaction patterns; do not import an entire application or its data-provider layer.
- Keep TEI's own domain model, accessibility standards, design tokens, and financial calculations authoritative.
- Treat external market data integrations as untrusted until independently verified and legally reviewed.
- Record the upstream repository, commit/tag, files adapted, license notice, and local changes for every copied component.

## Shortlist

| Project | What TEI should study | Initial decision | Main caution |
|---|---|---|---|
| [ReUI](https://github.com/keenthemes/reui) | Data grids, filters, date selectors, autocomplete, alerts, forms, stepper and dashboard composition | Primary component-pattern reference; use sparse checkout | MIT confirmed in LICENSE.md (Keenthemes Inc., 2025). Repository tree is large (9,265 entries at inspection); do not pull the full showcase app unnecessarily. |
| [OpenTerminal](https://github.com/ErTasselli/OpenTerminal) | Finance-terminal information density, workspace widgets, command palette, chart interactions, quote panels, screener and keyboard shortcuts | Primary finance UX reference | Its README describes US-market endpoints, including public/reverse-engineered providers. Do not reuse those providers as TEI data sources. Rebuild against verified DSE/BoT data contracts. |
| [Portfolio Analytics](https://github.com/EAlmazanG/portfolio-analytics) | Preview-before-apply spreadsheet ingestion, validation feedback, normalized analytics, reproducible app structure | Primary ingestion-workflow reference; full shallow clone suitable | MIT confirmed. Small repo (906 KB reported). Local single-user demo only: no authentication, authorization or tenant isolation. Adapt the workflow, not its portfolio model or sample records. |

## Recommended TEI adaptations

### 1. Research-grade data tables
Adopt a consistent table interaction model:
- Search, multi-column sorting, filters and pagination.
- Column visibility and pinning where useful.
- Sticky headers and clear units/currency in column labels.
- Row-level source/provenance drill-down.
- Export with applied filters and a visible data timestamp.
- Accessible keyboard navigation and responsive fallback layouts.

### 2. Market and security workspace
Study OpenTerminal's navigation and information hierarchy:
- Global security search / command palette.
- Watchlists and saved workspaces.
- Quote summary plus historical chart and related company information.
- Screener filters and comparison workflows.
- Keyboard shortcuts as optional accelerators, never the only way to operate.

Keep a calmer, more guided default than a professional trading terminal. TEI's primary audience includes students and academic researchers.

### 3. Safe research-data import
Adapt the preview-first flow:
1. Upload or select a source file.
2. Show detected sheets, reporting periods, row counts and source metadata.
3. Preview parsed values and validation warnings.
4. Allow corrections or rejection before approval.
5. Confirm import as a transaction.
6. Display an import summary and trace each observation to its source location.

Never silently replace an approved dataset or convert missing values to zero.

## Do not import

- Market data providers, scraping code, reverse-engineered endpoints or provider credentials from reference projects.
- Demo financial data as if it were Tanzanian market data.
- Authentication, database schema or deployment configuration without a separate security review.
- Large copied page trees that make TEI harder to maintain.

## Next inspection checklist

Before adapting a component:
- Pin the upstream repository and commit SHA.
- Inspect the license file and any component-specific notices.
- Check dependency versions, maintenance activity, accessibility and tests.
- Extract the smallest useful component or pattern.
- Adapt styling to TEI design tokens and add tests.
- Document attribution and local modifications.
- Verify that the feature works with TEI's own API contracts and realistic empty/loading/error states.

## Sources

- ReUI: https://github.com/keenthemes/reui
- OpenTerminal: https://github.com/ErTasselli/OpenTerminal
- Portfolio Analytics: https://github.com/EAlmazanG/portfolio-analytics

Last reviewed: 2026-12-07. This is an initial shortlist; upstream status and licensing must be rechecked at the time of reuse.


## Inspection findings (2026-12-07)

- ReUI is a shadcn-compatible React/TypeScript/Tailwind component catalogue. Its README documents 27 in-house primitives and a data grid built with TanStack Table and TanStack Virtual, including sorting, filtering, pagination, pinning, resizing, reordering, selection and virtualization. Prefer adding only specific registry components needed by TEI rather than importing its showcase application.
- OpenTerminal uses Next.js 15, React 19, Tailwind 4, Zustand, TanStack Query, lightweight-charts, Recharts, Express/TypeScript and SQLite. Its workspace/widget composition and chart controls are useful patterns. Its provider integrations are not approved TEI data sources.
- Portfolio Analytics uses FastAPI, Next.js 15, PostgreSQL, SQLAlchemy/Alembic and Docker Compose. Its XLSX preview/validation/transactional import workflow is particularly relevant. Its own security documentation explicitly limits it to a local single-user demonstration; TEI must not inherit that security model.
- All three upstream repositories were verified as public and unarchived at inspection. Their MIT license texts were checked for OpenTerminal and Portfolio Analytics; ReUI's LICENSE.md was checked. Preserve the copyright and license notices for any substantial copied code.
- GitHub metadata reported repository sizes of 137,366 KB (ReUI), 3,561 KB (OpenTerminal), and 906 KB (Portfolio Analytics). ReUI's recursive tree contained 9,265 entries, so the clone script uses sparse checkout for its component/registry source areas.

## Clone instructions

Run scripts/clone-reference-projects.ps1 from the local TEI repository directory in PowerShell. It creates a sibling folder named tei-reference-lab, outside the TEI repository, and shallow-clones the two small reference projects plus a sparse checkout of ReUI. This avoids mixing upstream projects into TEI's production source tree.
