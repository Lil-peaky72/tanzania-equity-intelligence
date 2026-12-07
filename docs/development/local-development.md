# Local Development

## Repository structure

- `apps/web`: Next.js user interface.
- `apps/api`: FastAPI application and HTTP boundary.
- `packages/contracts`: stable TypeScript API contracts.
- `modules/`: financial and data-domain logic (added in subsequent phases).
- `supabase/migrations`: approved, versioned database changes only.

## Requirements

- Node.js 22 or newer
- npm 10 or newer
- Python 3.12 or newer

## Web application

From the repository root:

```powershell
npm install
npm run dev
```

Open http://localhost:3000.

## API

Follow the instructions in [apps/api/README.md](../../apps/api/README.md).

## Data integrity in the foundation build

The dashboard intentionally contains no fabricated market data. Empty values and pending source statuses are explicit until verified source ingestion is implemented. Do not replace these placeholders with estimates or scraped values lacking provenance.

## Supabase

The web and API foundations do not require database credentials. Supabase clients, authentication, RLS and migrations will be added only after the access model and initial database design have passed review. Never place a service-role key in browser-exposed environment variables.
