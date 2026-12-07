# Repository Structure

The following is the target structure. Directories are introduced when their first implementation is ready; empty placeholder packages are avoided.

```text
tanzania-equity-intelligence/
├── apps/
│   ├── web/                    # Next.js presentation and interaction
│   └── api/                    # FastAPI composition root and HTTP layer
├── modules/
│   ├── market_data/
│   ├── company_intelligence/
│   ├── data_ingestion/
│   ├── data_validation/
│   ├── data_provenance/
│   ├── equity_valuation/
│   ├── fixed_income/
│   ├── portfolio_risk/
│   └── academic_research/
├── packages/
│   ├── shared-types/
│   └── api-contracts/
├── supabase/
│   ├── migrations/
│   └── seed/
├── tests/
│   ├── unit/
│   ├── integration/
│   └── financial_accuracy/
├── docs/
│   ├── architecture/
│   ├── database/
│   ├── methodology/
│   ├── decisions/
│   └── roadmap.md
├── .github/workflows/
├── .env.example
├── .gitignore
└── README.md
```

## Ownership rules

- `apps/web` owns routes, layouts, accessible components, and client state.
- `apps/api` owns HTTP routing, dependency wiring, authentication integration, and request/response mapping.
- `modules` own business concepts and domain rules; each module documents its public interface.
- `packages` own stable cross-application contracts only.
- `supabase/migrations` is the authoritative, ordered database change history.
- `tests/financial_accuracy` holds benchmark examples and independent expected results.

## React component rules

- Components render data and handle user interaction.
- Hooks coordinate UI state and API calls; they do not implement financial formulas.
- Domain calculations are imported from tested domain packages through API contracts.
- Components should have one clear responsibility and explicit props.
- Avoid giant page components, hidden global state, and circular imports.

## Python module rules

- Keep domain functions independent of web frameworks and database clients.
- Use typed domain inputs and outputs.
- Separate provider adapters, repositories, application services, and domain logic.
- Avoid generic utility dumping grounds; place code with the domain that owns it.
