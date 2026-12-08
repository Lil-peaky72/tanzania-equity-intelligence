"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import "./research-report.css";

type Report = {company:string;ticker:string;sector:string;asOf:string;analyst:string;rating:string;currentPrice:string;targetPrice:string;currency:string;horizon:string;summary:string;thesis:string;business:string;financials:string;valuation:string;drivers:string;risks:string;catalysts:string;governance:string;conclusion:string;sources:string;dcfValue:string;dcfDate:string;dcfMethod:string;dcfInputHash:string;dcfResultHash:string;wacc:string;growth:string;};
const initial:Report={company:"",ticker:"",sector:"",asOf:new Date().toISOString().slice(0,10),analyst:"",rating:"Not rated",currentPrice:"",targetPrice:"",currency:"TZS",horizon:"12 months",summary:"",thesis:"",business:"",financials:"",valuation:"",drivers:"",risks:"",catalysts:"",governance:"",conclusion:"",sources:"",dcfValue:"",dcfDate:"",dcfMethod:"",dcfInputHash:"",dcfResultHash:"",wacc:"",growth:""};
const KEY="tei.institutional-research-report.v1";
const fields:Array<{key:keyof Report;label:string;hint?:string;rows?:number}>=[
{key:"summary",label:"Investment summary",rows:4},{key:"thesis",label:"Investment thesis",rows:5},{key:"business",label:"Business and industry overview",rows:5},{key:"financials",label:"Financial performance and quality",rows:5},{key:"valuation",label:"Valuation methodology and interpretation",rows:5},{key:"drivers",label:"Key operating and financial drivers",rows:4},{key:"risks",label:"Principal risks",rows:4},{key:"catalysts",label:"Catalysts and monitoring points",rows:4},{key:"governance",label:"Corporate governance and capital allocation",rows:4},{key:"conclusion",label:"Conclusion and investment view",rows:4},{key:"sources",label:"Sources, citations and evidence locators",hint:"One source per line. Include document title, issuer, reporting period, publication date, page/table and URL or internal locator.",rows:6}];
function escapeHtml(s:string){return s.replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]??c));}
function pct(price:string,target:string){const p=Number(price),t=Number(target);return p>0&&Number.isFinite(t)?((t/p-1)*100).toFixed(2)+"%":"Not calculated";}
export function ResearchReportWorkspace(){
 const [report,setReport]=useState<Report>(initial);const [loaded,setLoaded]=useState(false);const [notice,setNotice]=useState("");
 useEffect(() => {
  let active = true;
  queueMicrotask(() => {
   if (!active) return;
   try {
    const raw = localStorage.getItem(KEY);
    let draft = initial;
    if (raw) {
     const parsed: unknown = JSON.parse(raw);
     if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) draft = { ...initial, ...parsed };
    }
    const dcfRaw = localStorage.getItem("tei.latest-reproducible-dcf.v1");
    if (dcfRaw) {
     const dcf = JSON.parse(dcfRaw);
     const provenance = dcf?.provenance;
     const result = dcf?.result;
     if (provenance && result && typeof result.value_per_share === "string") {
      draft = { ...draft, dcfValue: result.value_per_share, dcfDate: provenance.valuation_date ?? draft.dcfDate, dcfMethod: dcf.methodology_version ?? result.method_version ?? draft.dcfMethod, dcfInputHash: provenance.input_sha256 ?? draft.dcfInputHash, dcfResultHash: provenance.result_sha256 ?? draft.dcfResultHash, wacc: result.wacc ?? draft.wacc, growth: result.terminal_growth_rate ?? draft.growth };
      setNotice("Latest reproducible DCF result imported from this browser.");
     }
    }
    setReport(draft);
   } catch {
    setNotice("A saved draft or DCF snapshot could not be read.");
   } finally {
    setLoaded(true);
   }
  });
  return () => { active = false; };
 }, []);
 useEffect(() => {
  if (!loaded) return;
  try { localStorage.setItem(KEY, JSON.stringify(report)); } catch { /* Export remains available when storage is blocked. */ }
 }, [report, loaded]);
 function update(key:keyof Report,value:string){setReport(old=>({...old,[key]:value}));}
 function exportMarkdown(){const title=report.company||"Issuer research";const sections=fields.map(f=>`## ${f.label}\n\n${report[f.key]||"Not provided."}`).join("\n\n");const text=`# ${title} (${report.ticker||"Ticker not entered"})\n\n**Sector:** ${report.sector||"Not stated"}  \n**As of:** ${report.asOf}  \n**Analyst:** ${report.analyst||"Not stated"}  \n**View:** ${report.rating}  \n**Target price:** ${report.targetPrice?report.currency+" "+report.targetPrice:"Not stated"}  \n**Current price:** ${report.currentPrice?report.currency+" "+report.currentPrice:"Not stated"}  \n**Implied upside/downside:** ${pct(report.currentPrice,report.targetPrice)}\n\n${sections}\n\n## DCF audit trail\n\n- Value per share: ${report.dcfValue||"Not linked"}\n- Valuation date: ${report.dcfDate||"Not stated"}\n- Method: ${report.dcfMethod||"Not stated"}\n- WACC / terminal growth: ${report.wacc||"Not stated"} / ${report.growth||"Not stated"}\n- Input SHA-256: ${report.dcfInputHash||"Not recorded"}\n- Result SHA-256: ${report.dcfResultHash||"Not recorded"}\n\n*Research material for information and education. Not personal investment advice. Verify all inputs and source rights before publication.*`;const blob=new Blob([text],{type:"text/markdown;charset=utf-8"});const url=URL.createObjectURL(blob);const a=document.createElement("a");a.href=url;a.download=(report.ticker||"issuer")+"-research-report.md";a.click();URL.revokeObjectURL(url);setNotice("Markdown report exported.");}
 function clearDraft(){if(window.confirm("Clear this report draft from this browser?")){setReport(initial);setNotice("Draft cleared.");}}
 return <main className="rr-shell"><header className="rr-top"><Link href="/">TEI</Link><span>TANZANIA EQUITY INTELLIGENCE</span><span>RESEARCH PUBLICATIONS</span></header><div className="rr-content">
 <div className="rr-heading"><div><div className="rr-kicker">INSTITUTIONAL RESEARCH DESK</div><h1>Equity Research Report Generator</h1><p>Build a structured, evidence-led issuer report with valuation provenance and an export-ready print layout.</p></div><div className="rr-actions"><Link href="/equity-valuation">Open DCF valuation ↗</Link><button type="button" onClick={()=>window.print()}>Print / Save PDF</button><button type="button" onClick={exportMarkdown}>Export Markdown</button></div></div>
 <div className="rr-notice"><strong>Evidence and audit discipline</strong><span>Only enter verified facts and cite each source. This workspace stores drafts in this browser; it does not independently validate source rights, approve research or publish reports.</span></div>
 {notice?<p className="rr-status" role="status">{notice}</p>:null}
 <div>
 <section className="rr-panel"><div className="rr-kicker">REPORT IDENTITY</div><h2>Issuer and recommendation</h2><div className="rr-grid">
 <label>Company / issuer<input value={report.company} onChange={e=>update("company",e.target.value)} required/></label><label>Ticker / security code<input value={report.ticker} onChange={e=>update("ticker",e.target.value.toUpperCase())}/></label><label>Sector / industry<input value={report.sector} onChange={e=>update("sector",e.target.value)}/></label><label>Research as-of date<input type="date" value={report.asOf} onChange={e=>update("asOf",e.target.value)} required/></label><label>Analyst / author<input value={report.analyst} onChange={e=>update("analyst",e.target.value)}/></label><label>Investment view<select value={report.rating} onChange={e=>update("rating",e.target.value)}><option>Not rated</option><option>Buy</option><option>Accumulate</option><option>Hold</option><option>Reduce</option><option>Sell</option><option>Under review</option></select></label><label>Current share price<input type="number" min="0" step="any" value={report.currentPrice} onChange={e=>update("currentPrice",e.target.value)}/></label><label>Target price<input type="number" min="0" step="any" value={report.targetPrice} onChange={e=>update("targetPrice",e.target.value)}/></label><label>Currency<select value={report.currency} onChange={e=>update("currency",e.target.value)}><option>TZS</option><option>USD</option><option>KES</option><option>EUR</option></select></label><label>Investment horizon<input value={report.horizon} onChange={e=>update("horizon",e.target.value)}/></label></div><div className="rr-upside"><span>Implied target upside / downside</span><strong>{pct(report.currentPrice,report.targetPrice)}</strong><small>Calculated from the two manually entered prices; excludes dividends, fees and timing.</small></div></section>
 <section className="rr-panel"><div className="rr-kicker">REPORT BODY</div><h2>Research narrative</h2><div className="rr-sections">{fields.map(f=><label className="rr-field" key={f.key}><span>{f.label}</span>{f.hint?<small>{f.hint}</small>:null}<textarea rows={f.rows??4} value={report[f.key]} onChange={e=>update(f.key,e.target.value)} placeholder={"Write "+f.label.toLowerCase()+" with source references where relevant…"}/></label>)}</div></section>
 <section className="rr-panel"><div className="rr-kicker">VALUATION MODEL PROVENANCE</div><h2>Link the reproducible DCF result</h2><p className="rr-help">Run a reproducible DCF in the valuation lab. TEI imports the latest result and its input/result fingerprints from this browser. Re-run the DCF if assumptions change; this is a local handoff, not a server-side approved valuation record.</p><div className="rr-grid"><label>DCF intrinsic value per share<input value={report.dcfValue} onChange={e=>update("dcfValue",e.target.value)}/></label><label>DCF valuation date<input type="date" value={report.dcfDate} onChange={e=>update("dcfDate",e.target.value)}/></label><label>Method / version<input value={report.dcfMethod} onChange={e=>update("dcfMethod",e.target.value)} placeholder="FCFF DCF · 1.0.0"/></label><label>WACC<input value={report.wacc} onChange={e=>update("wacc",e.target.value)}/></label><label>Terminal growth<input value={report.growth} onChange={e=>update("growth",e.target.value)}/></label><label>Input SHA-256 fingerprint<input value={report.dcfInputHash} onChange={e=>update("dcfInputHash",e.target.value)}/></label><label className="rr-wide">Result SHA-256 fingerprint<input value={report.dcfResultHash} onChange={e=>update("dcfResultHash",e.target.value)}/></label></div><div className="rr-audit"><strong>Audit checklist</strong><span>Confirm the valuation date, currency, forecast period, share count, WACC, terminal growth and source evidence match the report before release.</span></div></section>
 <section className="rr-panel rr-disclosure"><strong>Publication controls</strong><p>Before circulation: independently review calculations; verify primary-source citations and data licensing; disclose conflicts of interest, analyst holdings and methodology limitations; obtain required approval. A generated report is a draft, not an approved research publication.</p><div className="rr-bottom-actions"><button type="button" onClick={exportMarkdown}>Export Markdown</button><button type="button" onClick={()=>window.print()}>Print / Save PDF</button><button className="rr-clear" type="button" onClick={clearDraft}>Clear draft</button></div></section>
 </div><footer className="rr-footer"><span>{loaded?"Draft autosaves in this browser":"Loading saved draft…"}</span><span>TEI · Evidence-first research workflow</span></footer>
 </div></main>;
}
