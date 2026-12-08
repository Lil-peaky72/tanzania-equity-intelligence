# Point-in-time cross-sectional factor scoring v1

## Purpose and scope

This method ranks one explicitly supplied issuer metric across an explicitly
supplied issuer universe at a stated information cut-off. It provides a
reproducible percentile ranking primitive; it is not a complete investment
factor model, portfolio construction system, forecast, or investment signal.

The caller supplies the metric values. TEI does not fetch, infer, or fabricate
prices, accounting values, market capitalisation, or issuer membership.

## Point-in-time controls

Each non-missing observation carries:

- issuer and factor identifiers
- observation date
- timezone-aware availability timestamp
- source reference

The scorer rejects observations dated after the cut-off, values unavailable
at the cut-off, naive timestamps, duplicate issuer-factor records, and values
outside the configured freshness window. The caller must supply an explicit
universe and exactly one record per member. Missing values require a reason
and remain excluded from ranking; they are not replaced with zero or an
estimated value.

The universe should include securities that were eligible at the historical
cut-off, including subsequently delisted securities where relevant, to reduce
survivorship bias. Universe membership itself is not authenticated by this
calculation module.

## Ranking

For a factor with n non-missing observations, observations are sorted by raw
value. Ties receive their average ordinal rank. The ascending percentile is:

`(average rank - 1) / (n - 1)`

For `higher_is_better`, the ascending percentile is used. For
`lower_is_better`, it is reversed. Percentiles range from zero to one.
Tied observations receive equal scores. Output ordering is descending score,
then issuer code for deterministic presentation.

A minimum scored count and minimum coverage ratio must be configured. Coverage
is scored issuers divided by the supplied universe size. Insufficient coverage
fails closed rather than presenting a ranking as representative.

## Factor definitions and interpretation

The scorer does not prescribe whether a metric is value, quality, momentum,
growth, size, or low volatility. The analyst must document each metric's
economic rationale, units, sign convention, accounting basis, lookback window,
sector treatment, and direction before using it. For example, a lower positive
P/E might be ranked as more attractive only after excluding or separately
handling negative earnings and ensuring comparable accounting periods.

Do not combine unrelated raw metrics into a composite without documented
normalisation, weights, missing-data policy, sector controls, and out-of-sample
validation. A percentile score is a relative position within the supplied
universe, not a probability, expected return, valuation conclusion, or buy/sell
recommendation.

## Data and model limitations

- Source references are carried through but not authenticated here.
- This module does not verify that inputs are approved; callers must retrieve
  them from a trusted, server-side approved-observation store.
- It does not adjust for corporate actions, FX, sector membership, free float,
  liquidity, accounting restatements, or survivorship by itself.
- A score cannot be calculated if point-in-time availability or the universe
  is unknown.
- No live DSE observations or performance claims are embedded in this method.
