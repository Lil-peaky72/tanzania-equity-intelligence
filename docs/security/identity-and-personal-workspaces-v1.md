# TEI identity and personal research-workspace foundation

**Status:** Proposed migration and security contract; not applied to the hosted database.  
**Supabase project:** Tanzania Equity Intelligence (dedicated project).  
**Scope:** Personal accounts, private workspaces, research projects, append-only project revisions, and read-only client audit history.

## Verified starting state

The dedicated Supabase project was inspected on 2026-12-08:
- Project status: `ACTIVE_HEALTHY`.
- Public schema: no application tables.
- Migration history: empty.
- Security issue check: completed with no warning findings returned.

This is a clean starting point. The migration in `supabase/migrations` is additive and does not modify Auth configuration, existing business data, or production secrets.

## Data model

| Table | Purpose | Client write policy |
|---|---|---|
| `user_profiles` | Display name and basic presentation profile, keyed to Auth user | Own row only |
| `research_workspaces` | Private personal research workspace | Own rows |
| `research_projects` | User-owned research projects | Own rows in own workspace |
| `research_project_revisions` | Immutable project snapshots | Insert and read own revisions; no update/delete |
| `research_audit_events` | Server-recorded event history | Read own events; no browser writes |

All ownership is derived from `auth.uid()`. No authorization role is accepted from profile fields, request JSON, or user-editable Auth metadata.

## Security properties

- Row-level security is enabled on every new table.
- No privileges are granted to `anon`.
- Authenticated table grants are explicit and paired with RLS policies.
- Updates use both `USING` and `WITH CHECK` to prevent ownership reassignment.
- Project rows must reference a workspace owned by the same authenticated user.
- Revision rows reference the matching project and owner through a composite foreign key.
- Revisions are append-only for browser clients.
- Audit events are not writable by browser clients; a future trusted server-side writer must append them.
- No service-role or secret key is used by the browser.

## Deliberate limitations

This first schema is personal-workspace only. It does not yet implement invitations, shared workspaces, institutional roles, team membership, administrator privileges, billing, or public project sharing. Those require a separate authorization model and adversarial tests.

The schema does not yet implement a complete login UI, OAuth/email confirmation flow, server-side session refresh, or API JWT validation. Those are the next implementation slice after this schema is reviewed and tested against a non-production database.

## Required verification before applying

1. Apply this migration only to an isolated development database or Supabase branch.
2. Verify anonymous requests cannot read or write any table.
3. Create two Auth users and verify each can only access their own profile, workspaces, projects, revisions, and audit events.
4. Verify user A cannot attach a project to user B's workspace or reassign ownership during update.
5. Verify revisions cannot be updated or deleted by authenticated clients.
6. Verify browser clients cannot insert audit events.
7. Run Supabase security/performance advisors and inspect Data API exposure/grants.
8. Only after those tests pass, approve and apply the migration to production.

## Future implementation sequence

1. Add Next.js server/browser Supabase clients using the current `@supabase/ssr` cookie-based pattern.
2. Add auth callback, sign-in, sign-out, and protected workspace routes. Server-side authorization must validate the user rather than trusting a client-provided session object.
3. Add a repository layer for workspace/project CRUD and revision creation.
4. Replace the thesis ledger's localStorage demo adapter with authenticated persistence while keeping synthetic demo data visibly separate.
5. Add server-side append-only audit writes and request correlation.
6. Add collaboration only after the personal ownership model is proven.

## Operational notes

Supabase's 2026 Data API change means newly created public tables should not be assumed to be exposed automatically. This migration explicitly grants only the authenticated role and relies on RLS for row-level authorization. Confirm the project's exposed-schema/Data API settings before enabling browser access.

Never place a Supabase service-role or secret key in a `NEXT_PUBLIC_*` variable or browser bundle.
