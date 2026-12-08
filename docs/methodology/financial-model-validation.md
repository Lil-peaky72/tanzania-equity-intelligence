# TEI Financial Model Validation

**Ruleset:** `financial-model-validation-v1`  
**Status:** Backend validation service with calculator-level analyst feedback  
**Scope:** CAPM, WACC, benchmark performance, DCF valuation and selected financial-statement reconciliations.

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

### Benchmark performance

- Reconciles Jensen's alpha to the supplied periodic asset mean, benchmark mean, risk-free rate and beta.
- Rejects negative tracking error and non-finite reported metrics.
- Flags undefined risk-adjusted ratios and samples shorter than 12 observations.
- A longer sample warning is not a statistical-significance test or assurance of stable estimates.

### Discounted cash flow

- Checks positive WACC, terminal growth above -100%, and WACC greater than terminal growth.
- Reconciles sequential forecast periods, discount factors, forecast present values and their total.
- Reconciles next-year terminal cash flow, Gordon-growth terminal value and its present value.
- Reconciles enterprise value, the net-debt/other-claims/non-operating-assets bridge, diluted shares and value per share.
- Rejects non-finite period inputs and flags invalid forecast-period numbering or a non-positive terminal-year cash flow.

## Important limitations

The CAPM, WACC, benchmark-performance, DCF and statement checks are available as reusable backend services. The Performance & Risk and Cost of Capital calculator pages also display calculator-level Passed / Warning / Failed checks, including sample-size, denominator, capital-structure, output-finiteness, country-risk and source-evidence checks. The current client-side panels are intentionally scoped to checks that can be established from those calculator inputs; they do not call the backend validation service or imply source verification. Other valuation, portfolio and fixed-income pages still require integration. It does not verify source documents, accounting classifications, audit status, corporate-action adjustments, or market-data provenance. Those require explicit source and workflow integration.

The cash reconciliation assumes the caller maps source concepts to the exact documented keys. It must not be used when the issuer's statement presentation does not support that mapping.

## Verification

The existing API quality workflow runs the full API test suite, including the new deterministic validation tests. The web quality workflow runs lint, frontend tests, type checking and a production build. Tests are in `apps/api/tests/test_financial_model_validation.py`. They cover reconciled and corrupted CAPM/WACC/DCF results, invalid tax and debt-cost assumptions, malformed DCF periods, non-finite DCF inputs, balanced and unbalanced accounting equations, cash reconciliation, unusual comparative movements, differing period durations and non-mutation of supplied inputs.
