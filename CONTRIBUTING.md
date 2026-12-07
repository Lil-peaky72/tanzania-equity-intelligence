# Contributing to TEI

## Before changing code

1. Read the architecture overview and relevant domain methodology.
2. Identify the owning module and its public interface.
3. Check whether the change affects financial conventions, data provenance, or permissions.
4. Add or update an architecture decision record when a lasting architectural choice changes.

## Engineering expectations

- Keep UI, application orchestration, domain logic, and persistence separate.
- Use explicit types and validate untrusted inputs.
- Keep financial functions deterministic and independently testable.
- Add benchmark, boundary, and invalid-input tests for calculation changes.
- Never replace missing data with zero without an explicit, documented method.
- Never commit credentials, private source documents, or production data.
- Use versioned migrations for database changes.
- Document source, units, conventions, and assumptions for financial data.

## Pull requests

A pull request should explain:
- What changed and why
- Which domain owns the change
- Data and security implications
- Tests executed and their results
- Any assumptions, limitations, or follow-up work

Do not merge a financial calculation change without tests against independently checked expected results.
