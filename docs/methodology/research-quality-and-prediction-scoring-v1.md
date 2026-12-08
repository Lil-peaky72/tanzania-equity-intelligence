# Research Quality, Thesis Governance and Prediction Scoring — v1

**Status:** Proposed methodology standard  
**Version:** 1.0.0  
**Scope:** Investment-research records, evidence assessment, thesis lifecycle, forecast registration, outcome evaluation and analyst process review.  
**Audience:** TEI analysts, students, lecturers, reviewers and software implementers.

## 1. Purpose and governing principles

TEI should make investment reasoning inspectable and falsifiable. A persuasive narrative, a model-generated answer, a correct forecast, or a positive return is not by itself proof of research quality.

The system must preserve the chain:

`source \rightarrow claim \rightarrow observation/calculation \rightarrow expectation \rightarrow thesis \rightarrow decision \rightarrow outcome review`

Apply these principles:

1. **Evidence is not opinion.** Model output, analyst commentary, management claims, market prices and independently verified facts are different claim types.
2. **Provenance precedes confidence.** A claim without a traceable source, time boundary and unit cannot support a durable conclusion.
3. **Freeze what was knowable.** Preserve the exact information set and thesis state available when a forecast or decision was registered.
4. **Make disconfirmation explicit.** Every active thesis identifies observations or events that would weaken or invalidate it.
5. **Score process separately from outcome.** A sound process can lose money; a poor process can get lucky.
6. **Unknown is not false.** Missing, stale, conflicting or incomparable data must not be silently converted into a pass, fail, zero or negative result.
7. **No automatic investment instruction.** Research actions and outcome scores do not authorize trades or portfolio changes.
8. **Respect source rights.** Evidence retention, ingestion, display and redistribution must comply with the applicable source-rights decision.

## 2. Canonical research objects

The implementation may use relational tables, typed domain objects or versioned documents, but it must preserve these logical objects and their relationships.

| Object | Purpose | Required relationship |
|---|---|---|
| Source record | Identifies the source, publisher, URL or private artifact, rights and dates | Referenced by evidence claims |
| Evidence claim | One specific factual claim, reported metric, management statement, assumption or interpretation | References source and relevant observation |
| Observation/calculation | A reported or calculated value with period, unit, currency and method | References source claim or calculation inputs |
| Thesis | Current investment rationale, bull/bear case, assumptions and invalidation conditions | Links to claims, expectations and predictions |
| Prediction | A measurable, time-bounded forecast registered before its outcome | Links to thesis and frozen information set |
| Decision record | Analyst's dated research action and rationale | Links to thesis revision and evidence |
| Outcome review | Evaluation of a prediction or thesis after its evaluation boundary | Links to original immutable prediction |
| Postmortem | Explains process strengths, errors and lessons | Links to outcome review without rewriting history |

Do not make one generic "note" record serve as all of these objects. They have different validation, immutability and evaluation rules.

## 3. Evidence classification and assessment

### 3.1 Claim types

At minimum distinguish:

- `verified_fact`: independently confirmed from an authoritative primary source or reproducible dataset.
- `reported_metric`: value reported by an issuer, regulator or data provider; retain the reporting basis.
- `company_claim`: statement attributable to management or the issuer, not automatically independently verified.
- `guidance_or_target`: forward-looking issuer statement with its original wording and period.
- `analyst_assumption`: explicit input chosen by the analyst.
- `forecast`: analyst's estimate of a future value or event.
- `derived_calculation`: output produced from retained inputs and a versioned formula.
- `interpretation`: analyst inference from one or more claims.
- `market_pricing`: price, yield, spread, volume or other market-implied information.
- `opinion_or_sentiment`: attributed view that is not a verified fact.
- `unverified_signal`: rumor or unconfirmed signal; it cannot be the sole support for a durable thesis.

Never label an AI-generated sentence as a verified fact merely because it is fluent or includes a plausible citation.

### 3.2 Source authority and evidence usefulness are separate

Use a source-authority classification, not a single opaque evidence score:

| Level | Typical source | Treatment |
|---|---|---|
| A1 | Regulator/exchange filing, audited issuer financial statement, official government statistical release | Highest authority for the specific matter within its scope |
| A2 | Issuer investor-relations release, signed management presentation, official company announcement | Authoritative for what the issuer disclosed; management claims remain attributable |
| A3 | Recognized market-data provider or established institutional source with documented methodology | Provider-specific coverage, timing and rights must be checked |
| A4 | Peer-reviewed research, reputable industry body or specialist publication | Useful context; check date, sample and applicability |
| A5 | Reputable journalism or attributed expert commentary | Corroborative/contextual, not a substitute for primary evidence |
| A6 | Social media, unattributed commentary, rumor or model-generated text | Discovery lead only until independently verified |

Authority is claim-dependent. An issuer is authoritative about what it announced, but not necessarily independent evidence that its forecast will be achieved. A DSE quote is evidence of the recorded market price under its stated convention, not proof of intrinsic value.

Separately assess each claim for:

- **Verification:** verified, source-reported, analyst-supplied, unverified, disputed.
- **Freshness:** current, acceptable for the historical period, preliminary, stale, unknown.
- **Relevance:** direct, indirect, contextual, immaterial.
- **Conflict:** none identified, unresolved conflict, contradicted, not checked.
- **Readiness:** supports durable conclusion, supports working view, monitoring only, blocks publication/actionability.
- **Rights:** permitted, restricted, pending review, prohibited or unknown under TEI's source policy.

Do not collapse these dimensions into one score that hides why evidence is weak.

### 3.3 Minimum claim provenance

Every material claim should retain:

- Stable claim ID and source ID
- Exact claim or normalized claim text
- Claim type and speaker/attribution
- Source publication date and retrieval timestamp (if retrieved)
- Information/as-of date and applicable fiscal period
- URL, document reference or private artifact reference
- Page/section/table/row locator where available
- Original language and translation basis when translated
- Currency, unit, accounting basis and period for numeric claims
- Verification, freshness, conflict and rights statuses
- Analyst note explaining its relevance and limitations

A source URL alone is insufficient when a document can change. Where retention is permitted, preserve document hash/version and a stable passage/page locator. For restricted sources, retain only metadata and permitted derived information; do not copy restricted content into TEI.

### 3.4 Evidence contribution rules

- A claim's presence in the ledger does not mean it supports the thesis.
- Supporting and contradicting evidence must both be visible.
- Management guidance is evidence of guidance, not evidence that the target has been achieved.
- Market-price movement is evidence of market reaction, not proof of a fundamental driver.
- A derived calculation must retain formula/method version, exact input references, units, currency and rounding convention.
- Material claims with unresolved conflicts must be downgraded or explicitly excluded.
- An evidence count is not evidence strength. Ten derivative articles repeating one press release are not ten independent sources.

## 4. Thesis specification and lifecycle

An active thesis must contain:

1. **Core thesis:** one concise, falsifiable statement.
2. **Variant view:** what the analyst believes differs from observable market expectations; if no credible expectations proxy exists, record a source gap rather than inventing consensus.
3. **Bull/base/bear cases:** drivers, assumptions and outcomes, with probabilities only when explicitly assigned and summing to 100%.
4. **Value drivers:** measurable variables such as volume, price, margins, capital intensity, cash conversion, leverage or discount rate.
5. **Supporting and disconfirming claims:** direct references to evidence IDs.
6. **Catalysts and review dates:** what may cause new information and when it can be assessed.
7. **Invalidation conditions:** observable conditions that would materially weaken or invalidate the thesis.
8. **Time horizon:** explicit expected period; do not evaluate a multi-year thesis against a one-month window.
9. **Currency and accounting basis:** relevant reporting currency, valuation currency and financial-statement basis.
10. **Refresh conditions:** source publication, material event, threshold breach, restatement, stale evidence or scheduled review.

Suggested lifecycle:

`draft \rightarrow active \rightarrow under_review \rightarrow (active | invalidated | closed)`

A thesis can also become `stale` when its refresh boundary is exceeded. Staleness is a data/review status, not proof the thesis is false. Record every transition with actor, timestamp, reason and evidence references. Never silently overwrite a prior thesis version.

## 5. Prediction registration contract

A prediction is eligible for formal scoring only if it is registered before its outcome is known and contains a sufficiently precise evaluation contract.

Required fields:

- Immutable prediction ID and thesis ID
- Original prediction statement
- Metric definition, unit, currency and accounting basis
- Entity/instrument and relevant fiscal or market period
- Baseline value and baseline date, if applicable
- Target value, threshold, range or event definition
- Direction and comparison rule
- Evaluation date/window and timezone convention
- Data source hierarchy and accepted actual-value source
- Benchmark and return basis when relative performance is predicted
- Corporate-action and FX treatment when relevant
- Original confidence/probability, if supplied
- Registration timestamp and registering user
- Frozen references to the evidence, observations, assumptions and methodology version available at registration
- Explicit limitations and conditions that make the result unscorable

### 5.1 Immutable registration

After registration, the original prediction, confidence, horizon, target, benchmark and evaluation rule must not be edited in place.

If the analyst changes their view:
- Create a new linked prediction or an explicitly labeled superseding version.
- Preserve the original and its registration timestamp.
- Record the reason for the change.
- Do not delete the original from hit-rate or process-review history.
- Do not allow a post-outcome revision to masquerade as a pre-outcome forecast.

A prediction that is registered after the relevant information was publicly available must be labeled retrospective and excluded from prospective forecast-performance statistics.

### 5.2 Point-in-time controls

The evaluation process must prevent look-ahead bias:

- Freeze the exact source/observation IDs and versions available at registration.
- Distinguish event date, reporting period end, source publication timestamp, retrieval timestamp and TEI approval timestamp.
- For financial statements, compare like-for-like fiscal periods, units, accounting standards and consolidated/standalone bases.
- A later restatement must not rewrite what was knowable at the original forecast date. Show both originally available and restated values where useful.
- Do not infer missing publication or availability timestamps.
- If a source's historical availability cannot be established, do not label the prediction point-in-time verified.

## 6. Outcome evaluation

### 6.1 Outcome states

Use explicit outcome states:

- `pending`: evaluation boundary has not arrived.
- `confirmed`: pre-registered success condition is met.
- `partially_confirmed`: a pre-defined range or partial condition is met.
- `rejected`: pre-registered condition is not met.
- `unresolved`: evidence is insufficient or conflicting.
- `unscorable`: original contract cannot be evaluated fairly (for example, metric definition changed or required source is unavailable).
- `cancelled_pre_outcome`: withdrawn before the outcome boundary; retain it and exclude it from accuracy denominators with reason.

Do not turn `unresolved` or `unscorable` into a miss or hit.

### 6.2 Numeric forecasts

For a numeric forecast (\hat y) and comparable actual (y), report:

- Signed error: (y-\hat y)
- Absolute error: (|y-\hat y|)
- Percentage error only when the denominator is meaningful and sufficiently far from zero
- Whether the pre-registered threshold/range was met
- Whether the actual is preliminary, audited, restated or otherwise qualified

For collections of forecasts, report MAE and, where appropriate, RMSE. Use MAPE cautiously: it is undefined at zero and unstable for small or negative denominators. Consider a scaled error measure when a meaningful scale exists. Never combine unlike metrics, currencies, fiscal periods or horizons into one error statistic without a documented normalization.

### 6.3 Event and directional forecasts

For binary event forecasts with a pre-registered probability (p) and outcome (o\in\{0,1\}), the Brier score is:

[
BS=(p-o)^2
]

Lower is better. Log loss may also be used with explicit probability clipping rules to avoid undefined logarithms. Preserve the original probability; do not replace it with a post-outcome confidence.

For a directional prediction without a probability, report hit/miss only against its exact pre-registered benchmark, metric and horizon. Directional hit rate alone does not measure economic value or calibration.

For probability forecasts, report calibration by probability bucket only when sample sizes are shown. Small samples should display the raw counts and uncertainty, not a misleading precision-heavy percentage. Use proper scoring rules over time; do not grade probability forecasts by accuracy alone.

### 6.4 Equity-return predictions

If a prediction concerns share-price performance, specify before registration:

- Price return or total shareholder return
- Currency and FX conversion basis
- Exact start and end dates or event window
- Benchmark/index and whether it is price or total return
- Treatment of dividends, splits, rights issues, suspensions and delistings
- Transaction-cost assumptions, if claiming investable performance
- Whether the comparison is absolute return or benchmark-relative return

For a simple benchmark-relative comparison, report both asset and benchmark returns and the active return. Do not attribute active return to thesis quality without a separate causal/attribution analysis.

For DSE securities, flag low liquidity, stale prices, zero-trading days, wide spreads and corporate-action data gaps. A last traded price is not automatically an executable price. Never infer a fill or realized investor return from a quoted close alone.

### 6.5 Separate thesis outcome from forecast outcome

A thesis may remain directionally sound even if a short-term catalyst is delayed; a forecast may be correct for reasons unrelated to the thesis. Evaluate each registered prediction against its own contract, then separately assess whether the thesis's core causal drivers were supported.

A share-price rise alone does not prove the operating thesis. A price decline alone does not disprove a multi-year operating thesis unless price performance was explicitly part of the registered thesis.

## 7. Process-quality review

Process quality is a structured review, not an unexplained AI-generated grade. Use the following dimensions, each rated `not_assessed`, `weak`, `adequate` or `strong`, with a written rationale and evidence references:

| Dimension | Review question |
|---|---|
| Source quality | Were appropriate primary/authoritative sources used and rights respected? |
| Provenance | Can material claims and calculations be reconstructed? |
| Fact/assumption separation | Were reported facts, management claims, analyst assumptions and interpretations clearly distinguished? |
| Counterevidence | Were credible opposing facts and alternative explanations considered? |
| Methodology | Were the selected valuation/statistical methods suitable and correctly applied? |
| Point-in-time discipline | Was the forecast based only on information available at registration? |
| Falsifiability | Were thresholds, horizons and invalidation conditions measurable in advance? |
| Uncertainty | Were data gaps, sensitivity, liquidity, currency and model limitations disclosed? |
| Decision discipline | Were changes documented rather than retrospectively rewritten? |

A process score may be summarized for navigation, but the underlying dimension ratings and reviewer rationale must remain visible. Do not imply psychometric precision or compare analysts using uncalibrated subjective scores.

### 7.1 Postmortem failure taxonomy

At review, classify relevant failure modes:

- `data_error`: source, unit, period, mapping, corporate action or timestamp error.
- `claim_verification_error`: unverified or misattributed claim treated as fact.
- `claim_weighting_error`: evidence was available but given inappropriate weight.
- `assumption_error`: key assumption was unsupported or unrealistic.
- `model_or_method_error`: formula, model choice or implementation was defective.
- `reasoning_error`: causal interpretation or inference was unsound.
- `timing_error`: direction may have been right but horizon/catalyst timing was wrong.
- `market_pricing_error`: the expected fundamental change did not translate into the predicted repricing.
- `external_shock`: outcome driven by a material event not reasonably included in the original scenario.
- `execution_or_liquidity_constraint`: paper return was not realistically executable.
- `not_an_error`: outcome was consistent with a reasonable ex-ante process.

More than one failure mode may apply. Explain what was knowable at the time; avoid hindsight bias.

## 8. Dashboard and reporting rules

Every performance summary must show:

- Numerator and denominator (for example, 7 confirmed / 12 scored).
- Counts of pending, unresolved, unscorable and retrospective records.
- Evaluation period, horizon and forecast type.
- Whether results are in-sample, prospective or retrospective.
- Benchmark, currency and total-return convention where relevant.
- Source coverage and data-quality limitations.
- Whether scores are analyst-reviewed or system-calculated.
- A visible warning when sample size is too small for meaningful comparison.

Do not:
- Rank analysts on raw hit rate without sample size, horizon and forecast mix.
- Combine short-term trading forecasts and multi-year fundamental forecasts.
- Treat positive returns as proof of process quality.
- Hide misses, cancelled forecasts or unresolved cases.
- Present model-generated confidence as a calibrated probability unless calibration has been empirically validated.
- use a single weighted "research quality" score as a substitute for the evidence and review record.

## 9. Tanzania and DSE-specific controls

1. **Fiscal periods:** store period start/end, fiscal-year label, publication date and whether values are quarterly, half-year, nine-month or full-year. Do not infer a fiscal year from calendar year alone.
2. **Accounting basis:** distinguish IFRS/consolidated from standalone issuer accounts and note material accounting-policy changes.
3. **Currency:** preserve original reporting currency and valuation currency separately. FX conversion requires a sourced rate, date, quote direction and method.
4. **Corporate actions:** dividends, splits, rights issues, bonus issues, suspensions and delistings must be handled explicitly in return calculations.
5. **Liquidity:** distinguish official close, last traded price, indicative quote and executable price. Flag stale observations and zero-volume sessions.
6. **Market calendar:** use a versioned DSE trading calendar and actual observed sessions; do not assume US trading-day conventions.
7. **Source hierarchy:** prioritize DSE/regulator disclosures, issuer-published reports, BoT, NBS and CMSA materials where relevant, subject to documented access and usage rights.
8. **Language:** preserve original Swahili or English source text for material translated claims; record the translation basis and reviewer where applicable.
9. **Thin history:** disclose short return histories, suspensions and sparse trading; do not manufacture volatility or beta precision.
10. **Rights gate:** discovery of a public URL does not grant TEI permission to scrape, retain, redistribute or commercially reuse the content.

## 10. Acceptance tests for implementation

A compliant implementation should demonstrate at least the following automated tests:

- AI-generated text cannot be persisted as verified evidence without an independent verification action and source reference.
- Source publication date, retrieval timestamp, observation date and approval timestamp remain distinct.
- Conflicting evidence remains visible and cannot silently be treated as resolved.
- An active thesis cannot be published without a core thesis, evidence references, horizon and invalidation/refresh conditions.
- Prediction registration freezes its original contract and information-set references.
- Edits after registration create a linked version/new prediction and preserve the original.
- Retrospective predictions are excluded from prospective accuracy metrics.
- A restatement published or approved after the prediction cutoff does not leak into point-in-time evaluation.
- Missing, stale, non-comparable or conflicting actuals produce unresolved/unscorable outcomes, not automatic misses.
- Probability scores use the originally registered probability and correct binary outcome.
- Numeric error metrics reject incompatible units, currencies, periods and denominator cases.
- Equity-return scoring requires an explicit return basis, dates, currency and benchmark where relative performance is claimed.
- Thinly traded/stale DSE prices trigger data-quality warnings and cannot be presented as executable prices.
- Dashboard statistics reconcile to visible scored records and show denominators.
- Process-quality ratings retain reviewer rationale and do not change automatically based on investment outcome.
- Ownership and authorization checks prevent one user from editing another user's private research records.
- Source-rights restrictions are enforced before retrieval/ingestion and before display/export.

## 11. Open implementation boundaries

This methodology does not prescribe a production database schema, scoring weights, an automated analyst ranking, a market-data vendor, a consensus feed or a trading workflow. Those require separate architecture, data-rights and user-governance decisions.

Start with explicit records and transparent deterministic evaluation. Add advanced calibration, causal attribution, portfolio-level outcome analysis or automated monitoring only when the required data coverage and validation are demonstrable.

## 12. Design references inspected

The following open-source projects were inspected for workflow patterns. Their concepts are references, not a license to copy implementation code or assume their data rights apply to TEI:

- **Mira** — claim-level evidence logs, separate source registry, claim taxonomy, thesis ledger, expectation map, event deltas, decision log and postmortem. https://github.com/byteseek/Mira
- **Thesis OS** — immutable prediction registration, native forecast horizons, outcome feedback and explicit separation of process score from result score. https://github.com/youngseongshin/thesis-investment-os
- **Portfolio Radar** — company trackers with thesis, risks, evidence provenance, change history and clearly labeled synthetic seed data. https://github.com/darsimbam/portfolio-radar
- **OpenTerminalUI** — research dossiers, sourced evidence, immutable revisions, frozen-data experiments, explicit exploratory versus point-in-time modes and data-quality labels. https://github.com/Hitheshkaranth/OpenTerminalUI

TEI should adapt these patterns to its own governance, source-rights controls, DSE conventions and deterministic financial-calculation standards. Do not import external source code or dependencies without a separate licence and security review.
