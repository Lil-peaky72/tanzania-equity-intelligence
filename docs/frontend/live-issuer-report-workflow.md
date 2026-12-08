# Live issuer-report workspace

The issuer-report page now uses the authenticated API rather than the fictional demo adapter.

## Browser configuration

Set these public web variables in the web deployment:

- `NEXT_PUBLIC_SUPABASE_URL`: Supabase project URL
- `NEXT_PUBLIC_SUPABASE_ANON_KEY`: Supabase anon/publishable key
- `NEXT_PUBLIC_TEI_API_URL`: base URL of the TEI FastAPI service, without an API path

On the API deployment, set `TEI_WEB_ORIGINS` to a comma-separated allow-list of the exact web origins (for example, the production Vercel origin and a staging origin). The API enables CORS only for those configured origins; it does not use a wildcard.

The browser signs in through Supabase Auth and keeps the access token in component memory only. A page refresh requires signing in again. The browser never receives the Supabase service-role key or the calculation service secret.

## Workflow

1. Sign in with an existing Supabase Auth account.
2. The API lists reports visible to the user's active global or issuer-scoped roles.
3. An analyst can register a report, upload PDF/CSV evidence, record a manual extraction run and submit unreviewed statement candidates.
4. An analyst can create an append-only candidate revision.
5. A separate validator validates the candidate or exact revision.
6. A separate reviewer makes the final approval/rejection decision.
7. Approved observations are fetched from the approved-only endpoint.

The API remains authoritative for role checks and maker-checker separation. The UI does not infer permissions from user metadata. Users without the necessary role receive the API's 403 response.

## Evidence upload and security

The web client base64-encodes a selected PDF or CSV and sends it to the authenticated evidence-upload endpoint. The API decodes it, enforces the 50 MB service limit, computes SHA-256, and passes it to the private evidence adapter. The adapter rejects uploads unless ClamAV returns a clean verdict and the Supabase bucket is verified private. Evidence rights remain `unassessed`; uploading a document does not grant redistribution or publication permission.

## Local and CI verification

The API supports a `GET /ready` dependency probe. It returns HTTP 200 only when the durable workflow service, PostgreSQL, private bucket and malware scanner are ready. `GET /health` remains a liveness probe.

No hosted database migration, bucket creation, service secret, ClamAV deployment, or production environment change is performed by this code change. Those are separate operator-approved deployment steps.
