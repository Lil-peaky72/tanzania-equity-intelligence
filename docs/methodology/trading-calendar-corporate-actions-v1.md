# Trading Calendar and Corporate Actions v1

**Status:** Deterministic domain contracts only. No live exchange calendar, issuer feed, price adjustment, database, or API integration.

## Trading calendars

A calendar is explicit and versioned. It defines an IANA timezone, validity range, regular weekday sessions, holidays, exceptional closures, and sourced special sessions (including early closes). Session lookup returns no session for weekends or dates without a matching rule, holidays, exceptional closures, dates outside the validity range, and a missing calendar. It never assumes that a weekday is a trading day.

Special sessions are explicit overrides of the regular schedule. An exceptional closure takes precedence and cannot conflict with a special session. Session times are local wall-clock values; callers must use the returned timezone name when converting to instants.

The included fixtures are synthetic tests only and are not an official DSE schedule. A production DSE calendar requires an authoritative published calendar and its source provenance.

## Corporate actions

The immutable event model supports cash and special dividends, stock splits, share consolidations, bonus issues, rights issues, and classified other events. It preserves instrument, announcement/ex/record/payment dates, action status, cash/ratio terms, currency, source reference, recording actor, and independent verification metadata.

Date relationships are validated. Dividend actions require an amount and currency; share-ratio actions require positive new/old share quantities; rights issues additionally require a subscription price and currency. Amounts must be finite and positive.

An event is eligible for downstream analytics only when it is confirmed or completed and has both a verifier and timezone-aware verification timestamp. Announced, cancelled, or unverified events fail closed. Cancellation requires a reason.

## No silent adjustments

This domain does not calculate adjusted prices, dividend-reinvested returns, share-count changes, or total-return series. It does not mutate historical prices. Any future adjustment engine must require a verified event, an explicit adjustment policy, a declared price basis, and traceable before/after outputs. Original reported values must remain recoverable.

## Research and implementation principles

The design follows established exchange-calendar practices (explicit sessions, holidays, breaks/special sessions) and transparent corporate-action provenance. It deliberately avoids importing a large third-party finance dependency into the API domain at this stage. Calendar and action records are independent of a particular vendor or exchange.

## Exclusions

- No scraping, automated DSE downloads, or provider integration.
- No fabricated or illustrative market observations outside tests.
- No Supabase schema, migrations, secrets, or production infrastructure changes.
- No frontend, API endpoints, schedulers, or background jobs.
- No implicit date inference or historical price adjustment.
