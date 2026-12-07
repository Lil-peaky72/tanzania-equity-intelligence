# Market Data Domain Foundation v1

**Status:** Domain contract only; not a live market-data integration.

## Purpose

Define immutable, normalized records for source-reported daily equity bars and
require explicit source-use permission before those records enter an analytical
workflow. The module does not fetch data, store data, adjust prices, or certify
that a publisher's figures are correct.

## Source rights are an input gate

A registered source records its source type, rights status, reviewed terms
version, optional terms URL, review timestamp, and permitted use cases.
Only a source with status `permitted` and a matching explicit use case can
pass the analytics gate. Unassessed, restricted, and prohibited sources fail
closed.

This is an application-level guard, not a legal determination. A human must
review the actual agreement and confirm that the intended use is covered.
Permission to view a website is not assumed to permit automated extraction,
bulk retention, redistribution, or commercial use.

## Daily equity bar

The normalized record preserves instrument code, trade date, OHLC prices,
volume, turnover, deal count, currency, source identifier, source record
reference, publication/capture timestamps, and price-adjustment basis.

Validation enforces finite non-negative numeric values, coherent OHLC ranges,
non-negative volume/turnover/deal count, ISO-style three-letter currency codes,
timezone-aware timestamps, and a documented method for adjusted prices.

The domain does not infer missing sessions, forward-fill prices, calculate
returns, convert currencies, or apply corporate-action adjustments.

## DSE-specific caution

The TEI Tanzania source catalog records restrictions in DSE terms against
automated extraction and identifies an education-agreement route for data
access. Do not scrape DSE pages or automate downloads unless the applicable
written permission explicitly allows the exact activity. Do not populate this
domain with illustrative or fabricated market prices.

## Explicit exclusions

- No provider adapter, scheduler, scraper, API client, or live data.
- No database schema, migration, Supabase access, or storage.
- No price history, index calculation, corporate-action engine, or FX conversion.
- No claim that a structurally valid bar is authentic or complete.
- No API endpoints or frontend changes.

## Verification

Tests cover OHLC consistency, finite/non-negative numeric values, timestamp
requirements, adjusted-price documentation, source-rights fail-closed
behaviour, permitted-use matching, and source identity linkage.
