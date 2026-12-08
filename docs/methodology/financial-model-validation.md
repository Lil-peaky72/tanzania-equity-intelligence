# TEI Financial Model Validation

**Ruleset:** `financial-model-validation-v1`  
**Status:** Initial reusable validation service  
**Scope:** CAPM, WACC and selected financial-statement reconciliations.

## Outcomes

- **Passed:** all checks applicable to the supplied model passed.
- **Warning:** calculation remains possible, but the analyst should review an unusual assumption, missing reconciliation input or material movement.
- **Failed:** at least one arithmetic or accounting reconciliation failed.

Validation is non-mutating. It does not repair, round, coerce, or impute analyst inputs. Every issue has a stable code, severity, explanation and affected-input list. A passed result means only that the implemented checks passed; it is not an audit opinion or confirmation that source data is authentic.

## Implemented checks

### CAPM

Reconciles reported cost of equity to:

`Ke = Rf + beta * ERP`

Negative beta and unusually large rate inputs are warnings rather than automatic failures because they can be mathematically possible. Rates are decimal fractions.

### WACC

Recomputes market-value equity and debt weights, after-tax cost of debt, and weighted average cost of capital. Any mismatch is a failure. Tax rates outside [0, 1] are failures.

### Financial statements

- Checks `total_assets = total_liabilities + total_equity` when all three reported totals exist.
- Checks `opening_cash + net_change_in_cash = closing_cash` only when all three explicitly named cash-flow concepts are supplied.
- Missing reconciliation inputs produce a warning, not an invented value.
- Compares matching line items only for same-currency, same-duration comparative periods.
- Flags movements at or above the configurable threshold (default 50%) as analyst-review warnings, not accounting errors.

## Important limitations

This increment provides a reusable backend validation service and deterministic tests. It does not yet attach validation reports to every API response or render a shared validation panel in all calculator pages. It does not verify source documents, accounting classifications, audit status, corporate-action adjustments, or market-data provenance. Those require explicit source and workflow integration.

The cash reconciliation assumes the caller maps source concepts to the exact documented keys. It must not be used when the issuer's statement presentation does not support that mapping.

## Verification

Tests are in `apps/api/tests/test_financial_model_validation.py`. They cover reconciled and corrupted CAPM/WACC results, balanced and unbalanced accounting equations, cash reconciliation, unusual comparative movements, differing period durations and non-mutation of supplied inputs.
