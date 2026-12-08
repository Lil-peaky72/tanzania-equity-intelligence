# Academic Research workspace

## Purpose

A browser workspace for running the existing deterministic academic-statistics
calculation engines on user-supplied observations. It is designed for
reproducible methods, explicit source notes and visible statistical limitations.

## Implemented methods

- Descriptive statistics: count, mean, median, minimum, maximum, range,
  population variance/standard deviation and sample variance/standard deviation.
- Pearson correlation: sample covariance and Pearson correlation coefficient.
- Simple ordinary least squares: intercept, slope, correlation, R-squared,
  residual sum of squares, residual standard error, fitted values and residuals.

The UI calls the existing allowlisted API routes:
- `POST /api/calculations/academic/descriptive-statistics`
- `POST /api/calculations/academic/correlation`
- `POST /api/calculations/academic/regression`

The web proxy keeps the shared API credential server-side. Inputs are
user-supplied and held in component state; this workspace does not persist
datasets or research outputs.

## Research integrity

- Source citation/reference and sample definition/units are required before
  calculation and shown with the returned result.
- Paired observations must be pre-aligned and supplied in the same order.
  The engine does not sort, join, impute, winsorise or remove outliers.
- Pearson correlation does not establish causation.
- OLS is an unweighted in-sample bivariate fit with intercept; no robust or
  clustered standard errors, confidence intervals or time-series corrections
  are supplied.
- The methodology version returned by the API is displayed with the result.
- No market data, sample data or conclusions are preloaded.

## Not included

- Persistent dataset library, project saving or collaboration.
- CSV file ingestion, missing-value treatment or panel/time-series estimators.
- Multiple regression, robust inference, diagnostics, hypothesis tests or
  academic document export.
- Public research publication or hosted deployment.
