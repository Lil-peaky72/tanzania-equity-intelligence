# Issuer-scoped authorization

## Grant semantics

The role-assignment table is the sole role source. A row with a null
`issuer_code` is a global grant. A row with an issuer code applies only to
that issuer. JWT user metadata is ignored.

The API now loads both grant types for the authenticated user and carries them
in the immutable actor context. Application commands authorize against the
issuer code obtained from the persisted report or candidate, never a
client-supplied issuer scope. This applies to report registration, evidence,
extraction, candidate intake, workspace reads, revisions, validation,
maker-checker decisions and approved-observation reads.

## Role matrix

| Operation | Required role |
|---|---|
| Register report, evidence, extraction, candidates | Analyst |
| Read report workspace | Analyst, validator, reviewer, data admin or reader |
| Create candidate revision | Analyst |
| Validate candidate | Validator |
| Final review decision | Reviewer |
| Read approved observations | Reader, analyst, validator, reviewer or data admin |

A global role can operate across issuers. An issuer-scoped role can operate
only where the exact issuer code matches. Multiple grants are additive.
Revoked grants are excluded by the identity query.

## Security boundaries

- Missing/invalid bearer credentials fail closed.
- Roles come from the server-controlled `tei_role_assignments` table.
- No issuer scope is accepted from request JSON as proof of authorization.
- Database RLS continues to enforce issuer-aware access through
  `tei_has_role(required_roles, target_issuer)`.
- The service-role credential remains server-side and is never returned.
- No hosted migration or role grant was applied as part of this change.

## Remaining release gates

The database migration must be applied and its RLS behavior exercised in a
controlled Supabase environment before enabling production workflows. Grant
administration, periodic access review and emergency revocation remain
operational controls.
