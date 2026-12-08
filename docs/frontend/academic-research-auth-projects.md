# Academic Research Lab: accounts and saved projects

The Academic Research Lab uses the existing Supabase Auth project and the existing
RLS-protected personal research workspace tables.

## Sign-in

- Use an existing TEI Supabase Auth account.
- The login route exchanges email/password with Supabase Auth on the server.
- Access and refresh tokens are stored only in HttpOnly, SameSite=Lax cookies.
- The browser receives only the user's ID and email; it never receives either token.
- Sign-out revokes the current Supabase session when possible and always clears local cookies.
- Account registration and password recovery remain managed by the existing account administration process.

The web deployment must provide:

- `NEXT_PUBLIC_SUPABASE_URL`
- `NEXT_PUBLIC_SUPABASE_ANON_KEY` (the value may be the Supabase publishable key)

Never place a Supabase service-role or secret key in a `NEXT_PUBLIC_*` variable.

## Saved research projects

Projects are stored in:

- `research_workspaces`
- `research_projects`
- `research_project_revisions`

The API uses the signed-in user's access token for every Data API request. Row Level
Security scopes all reads and writes to `auth.uid()`. Project revisions are append-only.
Each save creates a new revision, preserving the calculation inputs, result, source
reference, sample definition and methodology metadata together.

No service-role credential is used by the browser or by these project routes. No new
database migration is required; the existing identity/workspace migration must already
be applied.

## Calculation service readiness

The web server exposes `GET /api/calculations/health`. The Academic Research Lab
keeps calculation submission disabled until the API is reachable and the web deployment
has its server-side calculation credential.

Both the web and API deployments must have the same non-empty `TEI_API_SHARED_SECRET`.
The web deployment also requires `TEI_API_BASE_URL`. These are server-side variables;
do not use a `NEXT_PUBLIC_*` prefix. The API deployment must use HTTPS in production.

A successful health check verifies service reachability, not that an end-user has
permission to save a project or that the project has been persisted.
