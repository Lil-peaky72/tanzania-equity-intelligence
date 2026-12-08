# Trading calendar and corporate actions methodology

**Methodology version:** TEI-CAL-ACT-v1
**Status:** deterministic, in-memory domain contracts only. No official DSE schedule, issuer event feed, price adjustment engine, API integration, or persistence is included.

## 1. Trading-calendar semantics

A `TradingCalendar` describes one explicitly sourced and versioned schedule over the inclusive range `[valid_from, valid_to]`. It contains:

- an IANA timezone name;
- one regular local wall-clock session rule per configured weekday, with optional recurring breaks;
- explicit holiday and exceptional-closure dates;
- explicitly sourced special sessions, including early closes, and date-specific interruptions;
- schedule version, source reference, recorder, and independent verification state.

Absence of a calendar is `UNKNOWN_CALENDAR`; a date outside its stated range is `OUTSIDE_COVERAGE`; an in-range date with no session is `NON_TRADING_DAY`; an explicit session is `SESSION`. `is_trading_day` returns `None` for unknown calendar/coverage instead of reporting `False`. A range query requires the whole requested range to be covered and raises when the calendar is missing or coverage is incomplete.

Weekday rules are not evidence that an exchange operated on every matching date. The schedule must be sourced and independently verified before analytics. Holidays and exceptional closures override a recurring rule; a sourced special session overrides a regular session or listed holiday, but conflicts with an exceptional closure are rejected.

Recurring breaks are local intervals within a session. Date-specific interruptions have their own source ID and evidence reference. Breaks and interruptions must fall strictly within the session's UTC-converted boundaries and may not overlap; interruption sources must also be registered and rights-cleared for the requested analytical use.

### Time zones and session instants

The recorded session and break times are local wall-clock values in the named IANA timezone. Each resolved session also exposes `opens_at_utc`, `closes_at_utc`, and UTC intervals for its breaks and interruptions, derived by converting each date and boundary through the timezone database. A local boundary that is nonexistent during a daylight-saving transition or ambiguous during a repeated hour is rejected rather than guessed. An overnight session is not represented by this model and needs an explicit extension before use.

The API includes the `tzdata` package so IANA time-zone conversion works on hosts such as Windows that do not ship a system timezone database. The source's local times remain preserved alongside their UTC instants for auditability.

## 2. Source verification and rights

Schedule verification is distinct from legal/source-use permission:

- `PENDING`, `VERIFIED`, and `REJECTED` describe whether a human has authenticated the source information.
- The verifier must differ from the recorder, and verification timestamps must be timezone-aware and chronological.
- A `MarketDataSource` registration separately records source rights and permitted use cases.
- Before analytics, `require_calendar_eligible` requires a verified schedule, complete query coverage, registered sources for the base schedule and any included special sessions, and a permitted source use case.

Passing these checks does not prove that the schedule is factually complete; it proves only that the required structural review and source-rights gates were supplied. No synthetic test fixture is an official DSE calendar.

## 3. Corporate-action records

Each immutable event records an instrument, classified action type, event status, announcement/ex/record/payment dates when applicable, explicit cash/ratio terms, currency, source ID, source evidence reference, recorder, and source-verification state. A source publication date cannot follow its retrieval date; evidence timestamps and retrieval/recording timestamps must also be chronological.

Supported types are cash dividend, special dividend, stock split, share consolidation, bonus issue, rights issue, and `OTHER`. `OTHER` requires a human-readable classification. Dividend amounts and rights subscription prices are finite and non-negative; share-ratio components are finite and strictly positive. Split and bonus conversion multipliers must exceed one, while consolidation multipliers must be below one. For rights issues, the ratio represents new entitlement shares to existing shares and is not constrained to either direction. A zero cash amount remains an explicit zero rather than being treated as missing. Currency is mandatory for cash dividends and rights issues.

The source-verification status (`PENDING`, `VERIFIED`, `REJECTED`) is independent of the event status (`ANNOUNCED`, `CONFIRMED`, `CANCELLED`, `COMPLETED`). Rejected events require a reason; cancelled events require a separate cancellation reason. The analyst recording an event cannot be its verifier. Only a confirmed/completed event with independent verification and a registered source permitted for the requested use case may enter analytics. A public URL or a structurally valid record alone is not evidence of licensed use.

## 4. Corporate-action effects and formulas

All formulae below describe possible analytical transformations, not an instruction to rewrite source observations. Let:

- \(P_t^{reported}\) be a source-reported, unadjusted closing price;
- \(D_t\) be a verified cash dividend per share, in the same currency and share basis;
- \(n_{new}\) and \(n_{old}\) be the post-event and pre-event share quantities for split, consolidation, or bonus-basis conversion;
- \(k = n_{new}/n_{old}\) be that event's share multiplier;
- \(S\) be a rights subscription price per new share.

### Cash dividend return

For a holding entitled to the dividend, a simple-period gross return is:

\[
G_t = \frac{P_t^{reported} + D_t}{P_{t-1}^{reported}},
\qquad R_t = G_t - 1
\]

This simplified expression assumes a compatible price/share basis and the investor's entitlement to \(D_t\). It excludes taxes, fees, withholding, FX, and the precise cash reinvestment timestamp. A reinvested series requires an explicit reinvestment price and policy; it must not be inferred from a dividend event alone.

### Split, consolidation, and bonus issue

For a verified split/bonus/consolidation with multiplier \(k\), a pre-event price expressed on the post-event share basis is:

\[
P_{pre}^{post\ basis} = \frac{P_{pre}^{reported}}{k}
\]

The corresponding share quantity and volume basis transform as:

\[
N_{post\ basis} = kN_{pre},\qquad V_{post\ basis} = kV_{pre}
\]

These are analytical transformations, not replacements for the original reported values. The event identity, ratio, source, adjustment policy, input observations, effective date, and output must be retained so the result can be reproduced. A consolidation has \(0 < k < 1\), while a split or bonus-basis conversion has \(k > 1\). For a bonus issue announced as \(b\) additional shares for every \(o\) existing shares, the conversion multiplier is \((o+b)/o\), not \(b/o\).

### Rights issue

For a rights issue, \(n_{new}\) is the number of rights shares offered per \(n_{old}\) existing shares; this entitlement ratio is distinct from the total share-basis multiplier used above. If a theoretical ex-rights price is required under a fully subscribed, frictionless assumption, the theoretical ex-rights price (TERP) is:

\[
TERP = \frac{n_{old}P_{cum} + n_{new}S}{n_{old}+n_{new}}
\]

where \(P_{cum}\) is the cum-rights price. TERP is a model output, not an observed price. It depends on the investor's entitlement, exercise/transferability, subscription terms, and timing; do not calculate it when those assumptions are unresolved. Taxes, fees, financing, and fractional-share rules are excluded unless explicitly added to a later model.

### Total return

Total-return analysis combines price changes with verified cash distributions and any applicable share-basis changes. Each component must be applied once: a vendor-adjusted price series must not receive the same dividend or split adjustment again. If adjustment basis is unknown, the series is ineligible for an adjusted/total-return calculation. Corporate actions are not presumed absent when a source has no event record.

### Synthetic arithmetic examples

These are calculation examples only; none represents a Tanzanian issuer or market observation.

- If \(P_{t-1}=100\), \(P_t=102\), and a holder is entitled to \(D_t=3\), then the simplified gross return is \((102+3)/100=1.05\), or \(5\%\).
- For a 2-for-1 split, \(n_{new}=2\), \(n_{old}=1\), so \(k=2\). A reported pre-split price of 100 maps to 50 on the post-split share basis; 10 pre-event shares map to 20 shares.
- For a rights issue with \(n_{old}=4\), \(n_{new}=1\), \(P_{cum}=100\), and \(S=80\), TERP is \((4\cdot100+1\cdot80)/(4+1)=96\). This is a theoretical value under the stated assumptions, not an observed price.

## 5. Reproducibility and presentation rules

Any future adjusted-series or total-return calculation must record:

1. original, unadjusted price observations and their source IDs;
2. selected events, their source evidence, event/verification status, and exact ratios or amounts;
3. the adjustment/reinvestment policy and its version;
4. units, currency, timing, entitlement, rounding, and any analyst assumptions;
5. the resulting values separately from the reported observations.

Observed prices, analyst assumptions (such as investor participation or reinvestment policy), and calculated outputs must be labelled separately. No function in this domain currently computes any adjustment or total-return series.

## 6. Limitations

- No DSE sessions or holidays are embedded; no DSE data is fabricated or downloaded.
- No historical price, dividend return, share-count, TERP, or total-return calculation is implemented here.
- No automatic source discovery, external provider, API endpoint, database, or file persistence is included.
- Rights and verification are supplied by calling code; they do not prove source truth, completeness, or legal interpretation.
- Date-only corporate-action fields do not encode intraday announcement/ex-date timing.
- The calendar model does not yet support overnight sessions or multiple sessions per day.
