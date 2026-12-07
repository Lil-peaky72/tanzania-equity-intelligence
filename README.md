# Tanzania Equity Intelligence (TEI)

An academic financial intelligence platform for Tanzania's capital markets.

TEI brings together market data, issuer research, equity valuation, fixed-income analytics, portfolio risk, and reproducible academic research. Its central design principle is that **financial outputs must be traceable to source data, explicit assumptions, and tested calculation methods**.

## Product scope

- DSE equity market intelligence
- Issuer profiles and financial statement analysis
- Equity valuation: DCF, DDM, CAPM, WACC, multiples, scenarios, and sensitivities
- Fixed-income analytics for government and corporate securities
- Portfolio analytics and risk measurement
- Academic datasets, statistical analysis, and reproducible reports
- Learning materials with transparent worked examples

## Architecture

TEI is designed as a modular monolith:

- `apps/web`: Next.js, React, TypeScript, and Tailwind user interface
- `apps/api`: Python and FastAPI application
- `modules/`: independently testable financial and data-domain modules
- `supabase/`: versioned PostgreSQL migrations and seed data
- `packages/`: shared contracts and generated types
- `tests/`: unit, integration, and financial-accuracy tests
- `docs/`: architecture, methodology, governance, and decision records

See [Architecture](docs/architecture/overview.md) and [Development Roadmap](docs/roadmap.md).

## Non-negotiable principles

1. Never invent, silently infer, or silently overwrite financial observations.
2. Preserve original source documents and raw imported values.
3. Keep raw, reviewed, and calculated data logically distinct.
4. Attach provenance, currency, units, period, and source to financial observations.
5. Use deterministic, independently tested calculation functions.
6. Keep financial logic out of UI components.
7. Require review and an audit trail for material data corrections.
8. Do not expose Supabase service-role credentials in browser code.
9. Version every database change through migrations.
10. Make assumptions, limitations, and data freshness visible to users.

## Development status

**Phase 1 — Foundation:** application scaffold is implemented on `feat/phase-1-application-foundation`. The dashboard, Next.js web app, FastAPI health endpoint, shared TypeScript contracts and initial CI checks are in place. Local verification and review are pending. No production data has been loaded and no database schema has been migrated.

## Data sources

The intended primary-source hierarchy includes the Dar es Salaam Stock Exchange (DSE), Bank of Tanzania (BoT), National Bureau of Statistics (NBS), and issuer-published annual and interim reports. Availability, usage rights, redistribution permissions, and update frequency must be assessed before automating ingestion or publishing data.

## Security

Never commit credentials, access tokens, service-role keys, private source documents, or production environment files. Use `.env.example` for variable names and descriptions only.

## License

All rights reserved unless a separate license is added by the project owner.
