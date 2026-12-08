"use client";

import Link from "next/link";

import { useMemo, useState, type FormEvent } from "react";
import { issuerReportApi, signInWithPassword, type ApprovedObservationRecord, type AuthSession, type IssuerReportRecord } from "@/features/issuer-reports/issuer-report-api";
import "./company-research.css";

function formatValue(value: string | number | null, currency?: string | null, unit?: string, scale?: string) {
  if (value === null) return "Not reported";
  const numeric = Number(value);
  const rendered = Number.isFinite(numeric) ? new Intl.NumberFormat("en-TZ", { maximumFractionDigits: 3 }).format(numeric) : String(value);
  return [currency, rendered, scale && scale !== "unit" ? scale : "", unit].filter(Boolean).join(" ");
}
function latestByConcept(rows: ApprovedObservationRecord[]) {
  const sorted = [...rows].sort((a,b) => b.period_end.localeCompare(a.period_end));
  const map = new Map<string, ApprovedObservationRecord>();
  for (const row of sorted) if (!map.has(row.concept_code)) map.set(row.concept_code, row);
  return [...map.values()].sort((a,b) => a.concept_code.localeCompare(b.concept_code));
}

export function CompanyResearchWorkspace({ mode = "profile" }: { mode?: "profile" | "screener" }) {
  const [email,setEmail]=useState(""); const [password,setPassword]=useState("");
  const [session,setSession]=useState<AuthSession|null>(null);
  const [reports,setReports]=useState<IssuerReportRecord[]>([]);
  const [selected,setSelected]=useState("");
  const [observations,setObservations]=useState<ApprovedObservationRecord[]>([]);
  const [allRows,setAllRows]=useState<Array<{report:IssuerReportRecord; observation:ApprovedObservationRecord}>>([]);
  const [metric,setMetric]=useState(""); const [minimum,setMinimum]=useState(""); const [maximum,setMaximum]=useState("");
  const [busy,setBusy]=useState(false); const [error,setError]=useState(""); const [notice,setNotice]=useState("");

  async function signIn(event:FormEvent<HTMLFormElement>){
    event.preventDefault();setBusy(true);setError("");setNotice("");
    try{
      const auth=await signInWithPassword(email.trim(),password);setSession(auth);setPassword("");
      const registered=await issuerReportApi.listReports(auth.access_token);setReports(registered);
      setNotice(`Authenticated. ${registered.length} issuer report records are available to your account.`);
      if(mode==="screener"){
        const collected=await Promise.all(registered.map(async report=>{
          try { const rows=await issuerReportApi.approvedObservations(auth.access_token,report.id); return rows.map(observation=>({report,observation})); }
          catch { return []; }
        }));
        setAllRows(collected.flat());
      } else if(registered.length) await loadProfile(registered[0].id,auth.access_token);
    }catch(cause){setSession(null);setError(cause instanceof Error?cause.message:"Authentication failed.");}
    finally{setBusy(false);}
  }
  async function loadProfile(id:string,token=session?.access_token){
    if(!token)return;setBusy(true);setError("");setNotice("");
    try{const rows=await issuerReportApi.approvedObservations(token,id);setSelected(id);setObservations(rows);setNotice(`${rows.length} approved observations loaded with source lineage.`);}
    catch(cause){setError(cause instanceof Error?cause.message:"Could not load approved observations.");}
    finally{setBusy(false);}
  }
  const reportsForScreener=useMemo(()=>{
    const grouped=new Map<string,{report:IssuerReportRecord;rows:ApprovedObservationRecord[]}>();
    for(const item of allRows){const entry=grouped.get(item.report.id)??{report:item.report,rows:[]};entry.rows.push(item.observation);grouped.set(item.report.id,entry);}
    return [...grouped.values()];
  },[allRows]);
  const concepts=useMemo(()=>[...new Set(allRows.map(x=>x.observation.concept_code))].sort(),[allRows]);
  const matches=useMemo(()=>{
    if(!metric)return [];
    const lower=minimum.trim()===""?null:Number(minimum);const upper=maximum.trim()===""?null:Number(maximum);
    return allRows.filter(item=>{
      if(item.observation.concept_code!==metric||item.observation.value===null)return false;
      const value=Number(item.observation.value);if(!Number.isFinite(value))return false;
      return (lower===null||value>=lower)&&(upper===null||value<=upper);
    });
  },[allRows,metric,minimum,maximum]);
  const selectedReport=reports.find(r=>r.id===selected);
  const profileRows=latestByConcept(observations);

  return <main className="research-shell">
    <header className="research-header"><Link href="/">TEI</Link><span>TANZANIA EQUITY INTELLIGENCE</span><span className="research-header-right">{mode==="profile"?"COMPANY RESEARCH":"FUNDAMENTAL SCREENER"}</span></header>
    <div className="research-content">
      <div className="research-heading"><div><div className="research-kicker">EVIDENCE-LED EQUITY RESEARCH</div><h1>{mode==="profile"?"Company research profiles":"Fundamental stock screener"}</h1><p>{mode==="profile"?"Build issuer profiles from reviewed and approved financial observations.":"Screen issuers using verified, approved financial observations only."}</p></div><Link href="/">← Workspace</Link></div>
      {error?<p className="research-error" role="alert">{error}</p>:null}{notice?<p className="research-notice" role="status">{notice}</p>:null}
      {!session?<section className="research-card research-login"><div className="research-kicker">SECURE ACCESS</div><h2>Sign in to TEI research data</h2><p>Only approved issuer observations are included. Draft, rejected and unreviewed candidates are excluded.</p><form onSubmit={signIn}><label>Email<input type="email" required autoComplete="username" value={email} onChange={e=>setEmail(e.target.value)}/></label><label>Password<input type="password" required autoComplete="current-password" value={password} onChange={e=>setPassword(e.target.value)}/></label><button disabled={busy}>{busy?"Connecting…":"Sign in securely"}</button></form></section>:
      mode==="profile"?<>
        <section className="research-card"><div className="research-card-heading"><div><div className="research-kicker">ISSUER REGISTER</div><h2>Select a company report</h2></div><span>{reports.length} records</span></div>
          {reports.length?<div className="research-report-list">{reports.map(r=><button key={r.id} className={selected===r.id?"selected":""} onClick={()=>loadProfile(r.id)} disabled={busy}><strong>{r.issuer_code}</strong><span>{r.title}</span><small>{r.period_start} — {r.period_end} · {r.reporting_currency} · {r.period_type}</small></button>)}</div>:<p className="research-empty">No issuer reports are registered for this account yet. Create one in the issuer report workspace.</p>}
        </section>
        {selectedReport?<><section className="research-card research-company-banner"><div><div className="research-kicker">ISSUER PROFILE</div><h2>{selectedReport.issuer_code}</h2><p>{selectedReport.title}</p></div><div><span>REPORTING PERIOD</span><strong>{selectedReport.period_start} — {selectedReport.period_end}</strong><small>{selectedReport.consolidation_scope} · {selectedReport.reporting_currency}</small></div></section>
          <section className="research-card"><div className="research-card-heading"><div><div className="research-kicker">APPROVED FINANCIAL DATA</div><h2>Latest approved observations</h2></div><span>{profileRows.length} concepts</span></div>
            {profileRows.length?<div className="research-table-wrap"><table><thead><tr><th>Financial concept</th><th>Period</th><th>Reported value</th><th>Source</th><th>Rights</th></tr></thead><tbody>{profileRows.map(row=><tr key={row.candidate_id}><td><strong>{row.concept_code}</strong></td><td>{row.period_start} — {row.period_end}</td><td>{formatValue(row.value,row.currency_code,row.unit,row.scale)}</td><td>{row.source_title}<small>{row.source_name} · {row.source_locator}</small></td><td>{row.rights_status}</td></tr>)}</tbody></table></div>:<p className="research-empty">No approved observations exist for this report. Submit evidence and complete maker-checker review in Issuer Reports.</p>}
          </section></>:null}
      </>:<>
        <section className="research-metrics"><article><span>ISSUER REPORTS</span><strong>{reports.length}</strong></article><article><span>APPROVED OBSERVATIONS</span><strong>{allRows.length}</strong></article><article><span>FINANCIAL CONCEPTS</span><strong>{concepts.length}</strong></article><article><span>ISSUERS WITH APPROVED DATA</span><strong>{reportsForScreener.length}</strong></article></section>
        <section className="research-card"><div className="research-kicker">SCREEN CONDITIONS</div><h2>Choose an approved financial concept</h2><div className="research-filter"><label>Financial concept<select value={metric} onChange={e=>setMetric(e.target.value)}><option value="">Select a concept</option>{concepts.map(c=><option key={c} value={c}>{c}</option>)}</select></label><label>Minimum value<input type="number" value={minimum} onChange={e=>setMinimum(e.target.value)} placeholder="No minimum"/></label><label>Maximum value<input type="number" value={maximum} onChange={e=>setMaximum(e.target.value)} placeholder="No maximum"/></label></div><p className="research-hint">Filters apply to the raw reported value and unit of the selected concept. Compare like-for-like units and periods; this is not a P/E or recommendation engine.</p></section>
        <section className="research-card"><div className="research-card-heading"><div><div className="research-kicker">MATCHING OBSERVATIONS</div><h2>Screen results</h2></div><span>{matches.length} matches</span></div>{matches.length?<div className="research-table-wrap"><table><thead><tr><th>Issuer</th><th>Report</th><th>Period</th><th>Concept</th><th>Value</th><th>Source status</th></tr></thead><tbody>{matches.map((item,i)=><tr key={item.observation.candidate_id+"-"+i}><td><strong>{item.report.issuer_code}</strong></td><td>{item.report.title}</td><td>{item.observation.period_start} — {item.observation.period_end}</td><td>{item.observation.concept_code}</td><td>{formatValue(item.observation.value,item.observation.currency_code,item.observation.unit,item.observation.scale)}</td><td>{item.observation.rights_status}</td></tr>)}</tbody></table></div>:<p className="research-empty">{metric?"No approved observations match these conditions.":"Choose a concept to screen the approved observations."}</p>}</section>
      </>}
      {session?<div className="research-session"><span>Signed in as {session.user.email??session.user.id}</span><button onClick={()=>{setSession(null);setReports([]);setObservations([]);setAllRows([]);setSelected("");}}>Sign out</button></div>:null}
    </div>
  </main>;
}
