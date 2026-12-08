"use client";

import Link from "next/link";
import {
  Activity,
  ArrowLeft,
  BarChart3,
  BookOpen,
  CheckCircle2,
  CircleAlert,
  FlaskConical,
  Info,
  LockKeyhole,
  ShieldCheck,
  Sigma,
} from "lucide-react";
import { useMemo, useState, type FormEvent } from "react";

type AnalysisKind = "descriptive" | "correlation" | "regression";
type CalculationResult = Record<string, unknown>;

const ANALYSES: Array<{ id: AnalysisKind; title: string; detail: string }> = [
  { id: "descriptive", title: "Descriptive statistics", detail: "Distribution and dispersion of one variable" },
  { id: "correlation", title: "Pearson correlation", detail: "Paired association between two variables" },
  { id: "regression", title: "Simple OLS regression", detail: "Unweighted bivariate regression with intercept" },
];

function parseObservations(raw: string, label: string): string[] {
  const tokens = raw.trim().split(/[\s,;]+/).filter(Boolean);
  if (tokens.length === 0) throw new Error(`Enter observations for ${label}.`);
  if (tokens.length > 10000) throw new Error(`${label} exceeds the 10,000-observation limit.`);
  const decimalPattern = /^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$/;
  for (const [index, token] of tokens.entries()) {
    if (!decimalPattern.test(token) || !Number.isFinite(Number(token))) {
      throw new Error(`${label}, observation ${index + 1} is not a finite decimal number: "${token}".`);
    }
  }
  return tokens;
}

function record(value: unknown): CalculationResult {
  if (typeof value !== "object" || value === null || Array.isArray(value)) {
    throw new Error("The calculation service returned an unexpected result.");
  }
  return value as CalculationResult;
}

function metricValue(value: unknown): string {
  if (value === null || value === undefined) return "Not defined";
  return String(value);
}

function ResultMetric({ label, value, note }: { label: string; value: unknown; note?: string }) {
  return (
    <article className="academic-result-metric">
      <span>{label}</span>
      <strong>{metricValue(value)}</strong>
      {note ? <small>{note}</small> : null}
    </article>
  );
}

export function AcademicResearchWorkspace() {
  const [analysis, setAnalysis] = useState<AnalysisKind>("descriptive");
  const [xName, setXName] = useState("Independent variable (X)");
  const [yName, setYName] = useState("Dependent variable (Y)");
  const [xValues, setXValues] = useState("");
  const [yValues, setYValues] = useState("");
  const [sourceReference, setSourceReference] = useState("");
  const [sampleDefinition, setSampleDefinition] = useState("");
  const [isRunning, setIsRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<CalculationResult | null>(null);
  const [runMetadata, setRunMetadata] = useState<{ calculation: string; methodologyVersion: string; sourceReference: string; sampleDefinition: string } | null>(null);

  const selectedAnalysis = useMemo(
    () => ANALYSES.find((item) => item.id === analysis) ?? ANALYSES[0],
    [analysis],
  );

  function updateInput<T>(setter: (value: T) => void, value: T) {
    setter(value);
    setError(null);
    setResult(null);
    setRunMetadata(null);
  }

  function changeAnalysis(next: AnalysisKind) {
    setAnalysis(next);
    setError(null);
    setResult(null);
    setRunMetadata(null);
  }

  async function runAnalysis(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setResult(null);
    setRunMetadata(null);
    let observationsX: string[] = [];
    let observationsY: string[] = [];
    try {
      if (!sourceReference.trim() || !sampleDefinition.trim()) {
        throw new Error("Add a source citation and sample definition before running a research calculation.");
      }
      if (analysis === "descriptive") {
        observationsY = parseObservations(yValues, yName || "the variable");
      } else {
        observationsX = parseObservations(xValues, xName || "X");
        observationsY = parseObservations(yValues, yName || "Y");
        if (observationsX.length !== observationsY.length) {
          throw new Error("X and Y must contain the same number of observations in the same order. No automatic alignment or missing-value filling is performed.");
        }
        if (observationsX.length < 2) {
          throw new Error("Paired analysis requires at least two observations.");
        }
      }

      const endpoint = analysis === "descriptive"
        ? "descriptive-statistics"
        : analysis === "correlation" ? "correlation" : "regression";
      const payload = analysis === "descriptive"
        ? { observations: observationsY }
        : { x_observations: observationsX, y_observations: observationsY };

      setIsRunning(true);
      const response = await fetch(`/api/calculations/academic/${endpoint}`, {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify(payload),
        cache: "no-store",
      });
      const responseText = await response.text();
      let responsePayload: unknown;
      try {
        responsePayload = responseText ? JSON.parse(responseText) : {};
      } catch {
        throw new Error("The calculation service returned invalid JSON.");
      }
      if (!response.ok) {
        const detail = typeof responsePayload === "object" && responsePayload !== null && "detail" in responsePayload
          ? (responsePayload as { detail?: unknown }).detail
          : null;
        throw new Error(typeof detail === "string" ? detail : `Calculation failed (${response.status}).`);
      }
      const envelope = record(responsePayload);
      setResult(record(envelope.result));
      setRunMetadata({
        calculation: typeof envelope.calculation === "string" ? envelope.calculation : endpoint,
        methodologyVersion: typeof envelope.methodology_version === "string" ? envelope.methodology_version : "Not supplied",
        sourceReference: sourceReference.trim(),
        sampleDefinition: sampleDefinition.trim(),
      });
    } catch (runError) {
      setError(runError instanceof Error ? runError.message : "The research calculation could not be completed.");
    } finally {
      setIsRunning(false);
    }
  }

  return (
    <main className="app-shell academic-shell">
      <aside className="sidebar">
        <Link className="brand" href="/" aria-label="TEI home">
          <span className="brand-mark" aria-hidden="true"><span /><span /><span /></span>
          <span className="brand-copy"><strong>TEI</strong><small>TANZANIA EQUITY INTELLIGENCE</small></span>
        </Link>
        <div className="workspace-switcher">
          <div className="workspace-icon"><FlaskConical size={17} /></div>
          <div><strong>Academic research</strong><span>Quantitative methods</span></div>
        </div>
        <div className="nav-label">WORKSPACE</div>
        <nav className="main-nav" aria-label="Academic research navigation">
          <Link className="nav-item" href="/"><Activity size={17} /><span>Overview</span></Link>
          <Link className="nav-item" href="/market-intelligence"><BarChart3 size={17} /><span>Market intelligence</span></Link>
          <Link className="nav-item active" href="/academic-research"><FlaskConical size={17} /><span>Academic research</span><span className="active-dot" /></Link>
          <Link className="nav-item" href="/issuer-reports"><BookOpen size={17} /><span>Company intelligence</span></Link>
        </nav>
        <div className="sidebar-bottom">
          <div className="integrity-mini"><div className="integrity-icon"><ShieldCheck size={17} /></div><div><strong>Reproducible methods</strong><span>Versioned calculations</span></div></div>
          <div className="sidebar-foot"><span>TEI FOUNDATION</span><span>DEVELOPMENT</span></div>
        </div>
      </aside>

      <section className="main-area">
        <header className="topbar">
          <div className="breadcrumb"><Link href="/">Workspace</Link><span className="crumb-separator">/</span><strong>Academic research</strong></div>
          <div className="topbar-actions"><div className="environment-pill"><span /> DEVELOPMENT</div><div className="avatar" aria-label="Guest workspace">G</div></div>
        </header>

        <div className="content academic-content">
          <div className="academic-back"><Link href="/"><ArrowLeft size={14} /> Back to overview</Link></div>
          <section className="academic-heading">
            <div>
              <div className="eyebrow"><span className="eyebrow-line" /> QUANTITATIVE RESEARCH TOOLKIT</div>
              <h1>Academic <em>research lab.</em></h1>
              <p>Run transparent statistical methods on your own observations, retain sample context, and inspect the exact methodology version used.</p>
            </div>
            <div className="academic-version-card"><span>CALCULATION ENGINE</span><strong>Decimal-based</strong><small><CheckCircle2 size={12} /> Versioned API methods</small></div>
          </section>

          <section className="academic-integrity-banner">
            <div><LockKeyhole size={18} /></div>
            <section><strong>Bring your own evidence</strong><p>No sample data, market prices or research conclusions are preloaded. Inputs are sent to the calculation API for this run only and are not saved as a dataset by this workspace.</p></section>
            <span><ShieldCheck size={14} /> NO SYNTHETIC DATA</span>
          </section>

          <section className="academic-analysis-tabs" aria-label="Choose a statistical method">
            {ANALYSES.map((item) => (
              <button key={item.id} type="button" className={analysis === item.id ? "active" : ""} aria-pressed={analysis === item.id} onClick={() => changeAnalysis(item.id)}>
                <strong>{item.title}</strong><span>{item.detail}</span>
              </button>
            ))}
          </section>

          <section className="academic-work-grid">
            <form className="academic-panel academic-input-panel" onSubmit={runAnalysis}>
              <div className="academic-panel-heading"><div><Sigma size={17} /><strong>Research input</strong></div><span>USER-SUPPLIED DATA</span></div>
              <label className="academic-field"><span>Source citation / reference</span><input value={sourceReference} onChange={(event) => updateInput(setSourceReference, event.target.value)} placeholder="Report title, URL, DOI or source reference" required /></label>
              <label className="academic-field"><span>Sample definition and units</span><input value={sampleDefinition} onChange={(event) => updateInput(setSampleDefinition, event.target.value)} placeholder="e.g. annual observations, TZS millions, FY2020–FY2025" required /></label>
              {analysis !== "descriptive" ? (
                <>
                  <label className="academic-field"><span>Variable X name</span><input value={xName} onChange={(event) => updateInput(setXName, event.target.value)} /></label>
                  <label className="academic-field"><span>{xName || "X"} observations</span><textarea value={xValues} onChange={(event) => updateInput(setXValues, event.target.value)} placeholder="Enter values separated by commas or new lines" rows={5} required /></label>
                </>
              ) : null}
              <label className="academic-field"><span>{analysis === "descriptive" ? "Variable name" : "Variable Y name"}</span><input value={yName} onChange={(event) => updateInput(setYName, event.target.value)} /></label>
              <label className="academic-field"><span>{analysis === "descriptive" ? "Observations" : `${yName || "Y"} observations`}</span><textarea value={yValues} onChange={(event) => updateInput(setYValues, event.target.value)} placeholder="Enter values separated by commas or new lines" rows={5} required /></label>
              <div className="academic-input-help"><Info size={14} /><span>Use decimal values only. Paired observations must already be aligned row-by-row; the engine will not sort, join or impute data.</span></div>
              {error ? <p className="academic-error" role="alert"><CircleAlert size={14} /> {error}</p> : null}
              <button className="academic-run-button" type="submit" disabled={isRunning}>
                {isRunning ? <><Activity className="academic-spinner" size={15} /> Calculating…</> : <><Sigma size={15} /> Run {selectedAnalysis.title}</>}
              </button>
            </form>

            <aside className="academic-panel academic-method-panel">
              <div className="academic-panel-heading"><div><BookOpen size={17} /><strong>Methodology notes</strong></div><span>METHOD BOUNDARY</span></div>
              {analysis === "descriptive" ? (
                <><h3>Descriptive statistics</h3><p>Reports count, mean, median, minimum, maximum, range, population variance and standard deviation, plus sample variance and standard deviation where defined.</p><ul><li>Sample dispersion is undefined for a single observation.</li><li>No winsorisation, imputation or outlier removal is performed.</li><li>Observation order is preserved in the supplied input.</li></ul></>
              ) : analysis === "correlation" ? (
                <><h3>Pearson product-moment correlation</h3><p>Reports sample covariance and Pearson&apos;s correlation coefficient for paired observations.</p><ul><li>Both series must have equal lengths and at least two observations.</li><li>Correlation is undefined if either series has zero variance.</li><li>Association does not establish causation.</li></ul></>
              ) : (
                <><h3>Simple ordinary least squares</h3><p>Fits the unweighted in-sample model Y = intercept + slope × X and reports fitted values and residuals.</p><ul><li>Requires at least two aligned pairs and non-zero variance in X.</li><li>Residual standard error is not defined with only two observations.</li><li>No robust errors, confidence intervals or time-series corrections are estimated.</li></ul></>
              )}
              <div className="academic-method-warning"><CircleAlert size={14} /><span>Statistical output is not an investment recommendation or proof of causal relationships. Document the data-generation process and limitations in your research.</span></div>
            </aside>
          </section>

          {result ? (
            <section className="academic-panel academic-results-panel" aria-live="polite">
              <div className="academic-panel-heading"><div><CheckCircle2 size={17} /><strong>Calculation results</strong></div><span>{runMetadata?.calculation ?? "COMPLETED"}</span></div>
              <div className="academic-result-meta"><span>Source: {runMetadata?.sourceReference ?? "—"}</span><span>Sample: {runMetadata?.sampleDefinition ?? "—"}</span><span>Methodology v{runMetadata?.methodologyVersion ?? "—"}</span></div>
              {analysis === "descriptive" ? (
                <div className="academic-results-grid">
                  <ResultMetric label="Observations" value={result.count} />
                  <ResultMetric label="Mean" value={result.mean} />
                  <ResultMetric label="Median" value={result.median} />
                  <ResultMetric label="Minimum" value={result.minimum} />
                  <ResultMetric label="Maximum" value={result.maximum} />
                  <ResultMetric label="Range" value={result.range} />
                  <ResultMetric label="Population variance" value={result.population_variance} />
                  <ResultMetric label="Population standard deviation" value={result.population_standard_deviation} />
                  <ResultMetric label="Sample variance" value={result.sample_variance} />
                  <ResultMetric label="Sample standard deviation" value={result.sample_standard_deviation} />
                </div>
              ) : analysis === "correlation" ? (
                <div className="academic-results-grid academic-results-grid-three">
                  <ResultMetric label="Paired observations" value={result.observation_count} />
                  <ResultMetric label="Pearson correlation (r)" value={result.correlation_coefficient} />
                  <ResultMetric label="Sample covariance" value={result.covariance} />
                </div>
              ) : (
                <>
                  <div className="academic-results-grid academic-results-grid-three">
                    <ResultMetric label="Paired observations" value={result.observation_count} />
                    <ResultMetric label="Intercept" value={result.intercept} />
                    <ResultMetric label="Slope" value={result.slope} />
                    <ResultMetric label="Correlation (r)" value={result.correlation_coefficient} />
                    <ResultMetric label="R-squared" value={result.r_squared} />
                    <ResultMetric label="Residual standard error" value={result.residual_standard_error} />
                  </div>
                  <details className="academic-detail-output"><summary>Inspect fitted values and residuals</summary><pre>{JSON.stringify({ fitted_values: result.fitted_values, residuals: result.residuals, residual_sum_of_squares: result.residual_sum_of_squares }, null, 2)}</pre></details>
                </>
              )}
              <p className="academic-result-footnote">Outputs are returned by the server-side Decimal calculation engine. No automatic rounding is applied to the stored result strings; the display formats numbers for readability.</p>
            </section>
          ) : (
            <section className="academic-empty-state"><div><FlaskConical size={20} /></div><strong>Your results will appear here</strong><p>Provide the source reference, sample definition and observations, then run a method to see the calculation output and methodology version.</p></section>
          )}

          <section className="academic-next-steps">
            <div><ShieldCheck size={16} /><strong>Research reproducibility checklist</strong></div>
            <ul><li>Record the source and access date in your research document.</li><li>Define units, frequency, sample period and treatment of missing observations.</li><li>Keep paired series in the same observation order and document exclusions.</li><li>Report methodology version and statistical limitations alongside results.</li></ul>
          </section>
          <footer className="page-footer"><span>© 2026 Tanzania Equity Intelligence</span><span><ShieldCheck size={13} /> Transparent methods · Traceable inputs · Reproducible outputs</span><Link href="/">Overview</Link></footer>
        </div>
      </section>
    </main>
  );
}
