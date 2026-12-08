"use client";

import { useCallback, useState, type FormEvent } from "react";
import { marketApi, marketSignIn, type MarketCoverage, type MarketSession, type MarketSource, type MarketBar } from "./market-intelligence-api";

const today = new Date().toISOString().slice(0, 10);
const yearAgo = new Date(Date.now() - 365 * 24 * 60 * 60 * 1000).toISOString().slice(0, 10);
function display(value: unknown) {
  if (value === null || value === undefined || value === "") return "—";
  return typeof value === "object" ? JSON.stringify(value) : String(value);
}
function rightsLabel(source: MarketSource) {
  const uses = Array.isArray(source.permitted_uses) ? source.permitted_uses.join(", ") : "not specified";
  return `${display(source.rights_status ?? "unassessed")} · uses: ${uses}`;
}

export function MarketIntelligenceWorkspace() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [session, setSession] = useState<MarketSession | null>(null);
  const [sources, setSources] = useState<MarketSource[]>([]);
  const [coverage, setCoverage] = useState<MarketCoverage[]>([]);
  const [bars, setBars] = useState<MarketBar[]>([]);
  const [instrument, setInstrument] = useState("TBL");
  const [start, setStart] = useState(yearAgo);
  const [end, setEnd] = useState(today);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);

  const refresh = useCallback(async (token: string) => {
    const [sourceResult, coverageResult] = await Promise.all([
      marketApi.sources(token), marketApi.coverage(token),
    ]);
    setSources(sourceResult.sources);
    setCoverage(coverageResult.coverage);
  }, []);

  async function signIn(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setError(""); setNotice("");
    try {
      const next = await marketSignIn(email.trim(), password);
      setSession(next); setPassword("");
      await refresh(next.access_token);
      setNotice("Connected to the authenticated TEI market-data service.");
    } catch (cause) {
      setSession(null);
      setError(cause instanceof Error ? cause.message : "Could not connect to market data.");
    } finally { setBusy(false); }
  }

  async function loadBars(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!session) return;
    setBusy(true); setError(""); setNotice(""); setBars([]);
    try {
      const result = await marketApi.bars(session.access_token, instrument.trim().toUpperCase(), start, end);
      setBars(result.records);
      setNotice(`${result.count} rights-filtered observations returned. ${result.rights_filter}.`);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not load observations.");
    } finally { setBusy(false); }
  }

  return (
    <main className="market-shell">
      <header className="market-header">
        <a href="/" aria-label="TEI home">TEI</a>
        <span>TANZANIA EQUITY INTELLIGENCE</span>
        <span className="market-header-status">{session ? "AUTHENTICATED SESSION" : "RESTRICTED DATA WORKSPACE"}</span>
      </header>
      <div className="market-content">
        <div className="market-title-row">
          <div><div className="market-kicker">DSE · MARKET INTELLIGENCE</div><h1>Market Intelligence Centre</h1>
            <p>Explore registered sources, data coverage and permitted historical equity observations.</p></div>
          <a className="market-back" href="/">← Workspace overview</a>
        </div>
        <section className="market-integrity">
          <strong>Evidence and rights controls are enforced</strong>
          <span>Analytics requests are served only from sources explicitly permitted for analytics. No prices are fabricated or substituted when coverage is absent.</span>
        </section>
        {error ? <p className="market-error" role="alert">{error}</p> : null}
        {notice ? <p className="market-notice" role="status">{notice}</p> : null}
        {!session ? (
          <section className="market-card market-signin">
            <div className="market-kicker">SECURE ACCESS</div><h2>Sign in to view market data</h2>
            <p>Use your TEI account. Access requires an assigned market-data reader, analyst, validator, reviewer or data-admin role.</p>
            <form onSubmit={signIn}>
              <label>Email address<input type="email" autoComplete="username" required value={email} onChange={event => setEmail(event.target.value)} /></label>
              <label>Password<input type="password" autoComplete="current-password" required value={password} onChange={event => setPassword(event.target.value)} /></label>
              <button disabled={busy}>{busy ? "Connecting…" : "Sign in securely"}</button>
            </form>
            <small>Credentials are sent directly to the configured Supabase Auth endpoint; they are not stored by this workspace.</small>
          </section>
        ) : (
          <>
            <section className="market-metrics">
              <article><span>REGISTERED SOURCES</span><strong>{sources.length}</strong></article>
              <article><span>COVERAGE SERIES</span><strong>{coverage.length}</strong></article>
              <article><span>OBSERVATIONS LOADED</span><strong>{bars.length}</strong></article>
              <article><span>ACCESS</span><strong>Authenticated</strong></article>
            </section>
            <section className="market-card">
              <div className="market-section-title"><div><div className="market-kicker">SOURCE REGISTER</div><h2>Data providers and permissions</h2></div>
                <button className="market-quiet" onClick={() => { setBusy(true); refresh(session.access_token).then(() => setNotice("Source register refreshed.")).catch(cause => setError(cause instanceof Error ? cause.message : "Refresh failed.")).finally(() => setBusy(false)); }} disabled={busy}>Refresh</button></div>
              {sources.length ? <div className="market-table-wrap"><table><thead><tr><th>Source</th><th>Rights status</th><th>Permitted uses</th></tr></thead><tbody>
                {sources.map((source, index) => <tr key={`${source.source_code}-${index}`}><td><strong>{source.source_code}</strong><small>{display(source.name ?? source.provider_name ?? "")}</small></td><td>{display(source.rights_status ?? "unassessed")}</td><td>{Array.isArray(source.permitted_uses) ? source.permitted_uses.join(", ") : "Not specified"}</td></tr>)}
              </tbody></table></div> : <p className="market-empty">No registered sources were returned for this account.</p>}
            </section>
            <section className="market-card">
              <div className="market-kicker">DATA COVERAGE</div><h2>Available series</h2>
              {coverage.length ? <div className="market-table-wrap"><table><thead><tr><th>Series</th><th>Code</th><th>First date</th><th>Latest date</th><th>Records</th></tr></thead><tbody>
                {coverage.map((item, index) => <tr key={`${display(item.source_code)}-${display(item.series_type)}-${index}`}><td>{display(item.series_type)}</td><td>{display(item.instrument_code ?? item.index_code)}</td><td>{display(item.first_observation)}</td><td>{display(item.last_observation)}</td><td>{display(item.observation_count)}</td></tr>)}
              </tbody></table></div> : <p className="market-empty">No imported coverage is available yet. This is a data-availability status, not a market value of zero.</p>}
            </section>
            <section className="market-card">
              <div className="market-kicker">HISTORICAL EQUITY OBSERVATIONS</div><h2>Daily price history</h2>
              <form className="market-query" onSubmit={loadBars}>
                <label>Instrument code<input value={instrument} onChange={event => setInstrument(event.target.value)} required maxLength={32} /></label>
                <label>From<input type="date" value={start} onChange={event => setStart(event.target.value)} required /></label>
                <label>To<input type="date" value={end} onChange={event => setEnd(event.target.value)} required /></label>
                <button disabled={busy || !instrument.trim() || end < start}>{busy ? "Loading…" : "Load observations"}</button>
              </form>
              {bars.length ? <div className="market-table-wrap"><table><thead><tr><th>Date</th><th>Open</th><th>High</th><th>Low</th><th>Close</th><th>Volume</th><th>Turnover</th></tr></thead><tbody>
                {bars.map((bar, index) => <tr key={`${bar.trade_date}-${index}`}><td>{bar.trade_date}</td><td>{display(bar.open)}</td><td>{display(bar.high)}</td><td>{display(bar.low)}</td><td><strong>{display(bar.close)}</strong></td><td>{display(bar.volume)}</td><td>{display(bar.turnover)}</td></tr>)}
              </tbody></table></div> : <p className="market-empty">Select an instrument and date range to query the permitted analytics series.</p>}
            </section>
            <div className="market-session-footer"><span>Signed in as {session.user.email ?? session.user.id}</span><button className="market-quiet" onClick={() => { setSession(null); setSources([]); setCoverage([]); setBars([]); }}>Sign out</button></div>
          </>
        )}
      </div>
    </main>
  );
}
