# Academic Research Statistics Methodology v1

**Implementation:** deterministic Decimal calculations  
**Scope:** descriptive statistics, paired Pearson correlation, simple bivariate OLS  
**Method version:** 1.0.0

## Descriptive statistics

For a finite sample of n observations, TEI reports count, arithmetic mean, median, minimum, maximum and range. It reports population variance using denominator n and sample variance using denominator n-1. For a one-observation dataset, sample variance and sample standard deviation are undefined and returned as null; population variance is zero.

## Pearson product-moment correlation

The Pearson coefficient is calculated from paired observations in their supplied order:

r = sum((x_i - mean_x)(y_i - mean_y)) / sqrt(sum((x_i - mean_x)^2) sum((y_i - mean_y)^2))

The result includes sample covariance using denominator n-1. At least two paired observations and non-zero variance in both variables are required. Inputs must already be aligned; the function does not sort, join, impute or remove missing values.

## Simple linear regression

The engine fits ordinary least squares with an intercept:

y_hat = intercept + slope * x

slope = sum((x_i - mean_x)(y_i - mean_y)) / sum((x_i - mean_x)^2)

intercept = mean_y - slope * mean_x

The result includes fitted values, residuals, residual sum of squares, R-squared and residual standard error. R-squared is returned as null when the dependent variable has zero total variation. Residual standard error is returned as null when n is two because residual degrees of freedom are zero.

## Interpretation and limitations

- Correlation measures linear association; it does not establish causation.
- OLS is unweighted and in-sample, with a single explanatory variable and an intercept.
- The implementation does not correct for heteroskedasticity, autocorrelation, clustering, endogeneity, omitted variables, non-stationarity or structural breaks.
- No p-values, confidence intervals, hypothesis tests, forecasting or causal claims are produced.
- Observations must be comparable, correctly paired, and measured on consistent units and periods before calculation.
- No missing-value imputation, outlier removal, winsorisation or transformation is performed.
- Decimal outputs are not rounded for display by this engine.
- Users must document data sources, sample selection, units and transformations in their research.
