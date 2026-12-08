"use client";

import Link from "next/link";
import { useEffect, useMemo, useState, type FormEvent } from "react";
import "./portfolio-studio.css";

type Kind = "BUY" | "SELL" | "DIVIDEND";
type Transaction = { id:string; portfolio:string; date:string; kind:Kind; symbol:string; quantity:number; price:number; fees:number; note:string };
type Price = { portfolio:string; symbol:string; price:number; asOf:string };
const KEY="tei.portfolio-studio.v1";
const money=(n:number)=>new Intl.NumberFormat("en-TZ",{style:"currency",currency:"TZS",maximumFractionDigits:0}).format(n);
const today=new Date().toISOString().slice(0,10);
const emptyForm={portfolio:"Main portfolio",date:today,kind:"BUY" as Kind,symbol:"",quantity:"",price:"",fees:"0",note:""};
export function PortfolioStudioWorkspace(){
 const [transactions,setTransactions]=useState<Transaction[]>([]);
 const [prices,setPrices]=useState<Price[]>([]);
 const [portfolioName,setPortfolioName]=useState("Main portfolio");
 const [form,setForm]=useState(emptyForm);
 const [priceForm,setPriceForm]=useState({symbol:"",price:"",asOf:today});
 const [loaded,setLoaded]=useState(false);
 const [message,setMessage]=useState("");
 const [error,setError]=useState("");
 const [filter,setFilter]=useState("All portfolios");
 useEffect(() => {
  let active = true;
  queueMicrotask(() => {
   if (!active) return;
   try {
    const raw = localStorage.getItem(KEY);
    if (raw) {
     const data: unknown = JSON.parse(raw);
     if (data && typeof data === "object" && "transactions" in data && "prices" in data && Array.isArray(data.transactions) && Array.isArray(data.prices)) {
      setTransactions(data.transactions as Transaction[]);
      setPrices(data.prices as Price[]);
     }
    }
   } catch {
    setError("Saved local portfolio data could not be read. Export a backup before clearing browser data.");
   } finally {
    setLoaded(true);
   }
  });
  return () => { active = false; };
 }, []);
 useEffect(() => {
  if (!loaded) return;
  try { localStorage.setItem(KEY, JSON.stringify({ transactions, prices })); } catch { /* Keep the in-memory portfolio usable if browser storage is full. */ }
 }, [transactions, prices, loaded]);
 const names=useMemo(()=>[...new Set([...transactions.map(t=>t.portfolio),...prices.map(p=>p.portfolio),portfolioName].filter(Boolean))].sort(),[transactions,prices,portfolioName]);
 const visible=filter==="All portfolios"?transactions:transactions.filter(t=>t.portfolio===filter);
 const holdings=useMemo(()=>{
  const grouped=new Map<string,{portfolio:string;symbol:string;shares:number;buyCost:number;sellProceeds:number;dividends:number;fees:number}>();
  for(const t of visible){const key=t.portfolio+"::"+t.symbol;const h=grouped.get(key)??{portfolio:t.portfolio,symbol:t.symbol,shares:0,buyCost:0,sellProceeds:0,dividends:0,fees:0};
   if(t.kind==="BUY"){h.shares+=t.quantity;h.buyCost+=t.quantity*t.price;}
   if(t.kind==="SELL"){h.shares-=t.quantity;h.sellProceeds+=t.quantity*t.price;}
   if(t.kind==="DIVIDEND")h.dividends+=t.price;
   h.fees+=t.fees;grouped.set(key,h);
  }
  return [...grouped.values()].map(h=>{const p=prices.find(x=>x.portfolio===h.portfolio&&x.symbol===h.symbol);const marketValue=p?h.shares*p.price:null;const netCapital=h.buyCost-h.sellProceeds+h.fees;return {...h,marketPrice:p?.price??null,asOf:p?.asOf??null,marketValue,netCapital,unrealized:marketValue===null?null:marketValue-netCapital,returnValue:marketValue===null?null:marketValue-netCapital+h.dividends};});
 },[visible,prices]);
 const totals=useMemo(()=>({invested:holdings.reduce((s,h)=>s+h.netCapital,0),dividends:holdings.reduce((s,h)=>s+h.dividends,0),marketValue:holdings.every(h=>h.marketValue!==null)?holdings.reduce((s,h)=>s+(h.marketValue??0),0):null,realized:holdings.reduce((s,h)=>s+h.sellProceeds,0)}),[holdings]);
 const portfolios=useMemo(()=>names.map(name=>{const rows=transactions.filter(t=>t.portfolio===name);const dividends=rows.filter(t=>t.kind==="DIVIDEND").reduce((s,t)=>s+t.price,0);const buys=rows.filter(t=>t.kind==="BUY").reduce((s,t)=>s+t.quantity*t.price+t.fees,0);const sells=rows.filter(t=>t.kind==="SELL").reduce((s,t)=>s+t.quantity*t.price-t.fees,0);const val=rows.reduce((s,t)=>s+(t.kind==="BUY"?t.quantity:t.kind==="SELL"?-t.quantity:0),0);return{name,transactions:rows.length,netInvested:buys-sells,dividends,netShares:val};}),[names,transactions]);
 function addTransaction(e:FormEvent){e.preventDefault();setError("");setMessage("");const q=Number(form.quantity),p=Number(form.price),fees=Number(form.fees);if(!form.symbol.trim()||!form.date||!Number.isFinite(q)||!Number.isFinite(p)||!Number.isFinite(fees)||q<0||p<0||fees<0){setError("Enter a valid symbol, date, quantity, price/amount and non-negative fees.");return;}if(form.kind!=="DIVIDEND"&&(q<=0||p<=0)){setError("Buy and sell transactions require positive quantity and price.");return;}if(form.kind==="DIVIDEND"&&p<=0){setError("Dividend amount must be positive.");return;}if(form.kind==="SELL"){const available=transactions.filter(t=>t.portfolio===form.portfolio&&t.symbol.toUpperCase()===form.symbol.trim().toUpperCase()).reduce((s,t)=>s+(t.kind==="BUY"?t.quantity:t.kind==="SELL"?-t.quantity:0),0);if(q>available){setError("Sale quantity exceeds recorded holdings. Add or correct purchase records first.");return;}}
 const row:Transaction={id:crypto.randomUUID(),portfolio:form.portfolio.trim(),date:form.date,kind:form.kind,symbol:form.symbol.trim().toUpperCase(),quantity:form.kind==="DIVIDEND"?0:q,price:p,fees,note:form.note.trim()};setTransactions(old=>[...old,row].sort((a,b)=>a.date.localeCompare(b.date)));setPortfolioName(form.portfolio.trim());setForm({...emptyForm,portfolio:form.portfolio.trim()});setMessage("Transaction recorded in this browser.");}
 function addPrice(e:FormEvent){e.preventDefault();const price=Number(priceForm.price);if(!priceForm.symbol.trim()||!Number.isFinite(price)||price<=0){setError("Enter a valid instrument and positive observed price.");return;}const row={portfolio:filter==="All portfolios"?portfolioName:filter,symbol:priceForm.symbol.trim().toUpperCase(),price,asOf:priceForm.asOf};setPrices(old=>[...old.filter(p=>p.portfolio!==row.portfolio||p.symbol!==row.symbol),row]);setMessage("Manual valuation updated. Record its source separately in the note field or research evidence.");setError("");setPriceForm({symbol:"",price:"",asOf:today});}
 function exportCsv(){const rows=[["portfolio","date","type","symbol","quantity","price_or_dividend_tzs","fees_tzs","note"],...transactions.map(t=>[t.portfolio,t.date,t.kind,t.symbol,String(t.quantity),String(t.price),String(t.fees),t.note])];const csv=rows.map(r=>r.map(v=>'"'+String(v).replaceAll('"','""')+'"').join(",")).join("\n");const url=URL.createObjectURL(new Blob([csv],{type:"text/csv;charset=utf-8"}));const a=document.createElement("a");a.href=url;a.download="tei-portfolio-transactions.csv";a.click();URL.revokeObjectURL(url);}
 return <main className="ps-shell"><header className="ps-top"><Link href="/">TEI</Link><span>TANZANIA EQUITY INTELLIGENCE</span><span>PORTFOLIO MANAGEMENT</span></header><div className="ps-content">
 <div className="ps-heading"><div><div className="ps-kicker">INVESTOR WORKSPACE</div><h1>Portfolio Management Studio</h1><p>Record transactions, monitor distributions and compare portfolio activity.</p></div><Link href="/">← Workspace</Link></div>
 <div className="ps-notice"><strong>Local workspace · not synced to an account</strong><span>Records are stored in this browser only. Prices are manual inputs, not live DSE quotes. Export regular backups; clearing browser data may erase this workspace.</span></div>
 {error?<p className="ps-error" role="alert">{error}</p>:null}{message?<p className="ps-message" role="status">{message}</p>:null}
 <section className="ps-panel"><div className="ps-panel-head"><div><div className="ps-kicker">PORTFOLIO SELECTOR</div><h2>Manage portfolios</h2></div><button onClick={()=>setFilter("All portfolios")} className={filter==="All portfolios"?"ps-active":""}>All portfolios</button></div><div className="ps-portfolios">{names.map(n=><button key={n} onClick={()=>{setFilter(n);setPortfolioName(n);setForm(f=>({...f,portfolio:n}));}} className={filter===n?"ps-selected":""}>{n}<small>{transactions.filter(t=>t.portfolio===n).length} transactions</small></button>)}</div><form className="ps-new-portfolio" onSubmit={e=>{e.preventDefault();if(portfolioName.trim()){setFilter(portfolioName.trim());setForm(f=>({...f,portfolio:portfolioName.trim()}));setMessage("Portfolio selected. Add its transactions below.");}}}><label>New or selected portfolio name<input value={portfolioName} onChange={e=>setPortfolioName(e.target.value)} maxLength={60}/></label><button type="submit">Select portfolio</button></form></section>
 <section className="ps-metrics"><article><span>NET CAPITAL DEPLOYED*</span><strong>{money(totals.invested)}</strong></article><article><span>DIVIDENDS RECORDED</span><strong>{money(totals.dividends)}</strong></article><article><span>VALUED HOLDINGS</span><strong>{totals.marketValue===null?"Incomplete":money(totals.marketValue)}</strong></article><article><span>SALE PROCEEDS</span><strong>{money(totals.realized)}</strong></article></section>
 <div className="ps-grid"><section className="ps-panel"><div className="ps-kicker">TRANSACTION REGISTER</div><h2>Record an investment activity</h2><form className="ps-form" onSubmit={addTransaction}><label>Portfolio<input value={form.portfolio} onChange={e=>setForm({...form,portfolio:e.target.value})} required/></label><label>Transaction type<select value={form.kind} onChange={e=>setForm({...form,kind:e.target.value as Kind})}><option value="BUY">Buy / contribution</option><option value="SELL">Sell / disposal</option><option value="DIVIDEND">Dividend received</option></select></label><label>Transaction date<input type="date" value={form.date} onChange={e=>setForm({...form,date:e.target.value})} required/></label><label>Instrument code<input value={form.symbol} onChange={e=>setForm({...form,symbol:e.target.value})} placeholder="e.g. TBL" required/></label>{form.kind!=="DIVIDEND"?<label>Quantity<input type="number" min="0.000001" step="any" value={form.quantity} onChange={e=>setForm({...form,quantity:e.target.value})} required/></label>:null}<label>{form.kind==="DIVIDEND"?"Dividend amount (TZS)":"Unit price (TZS)"}<input type="number" min="0.000001" step="any" value={form.price} onChange={e=>setForm({...form,price:e.target.value})} required/></label><label>Fees (TZS)<input type="number" min="0" step="any" value={form.fees} onChange={e=>setForm({...form,fees:e.target.value})}/></label><label className="ps-wide">Notes<input value={form.note} onChange={e=>setForm({...form,note:e.target.value})} placeholder="Broker, contract note reference, source…"/></label><button className="ps-primary" type="submit">Save transaction</button></form></section>
 <section className="ps-panel"><div className="ps-kicker">VALUATION INPUT</div><h2>Update an instrument price</h2><p className="ps-help">Enter a price from a source you have permission to use. The as-of date is retained with the valuation.</p><form className="ps-form ps-price-form" onSubmit={addPrice}><label>Instrument code<input value={priceForm.symbol} onChange={e=>setPriceForm({...priceForm,symbol:e.target.value})} required placeholder="TBL"/></label><label>Price (TZS)<input type="number" min="0" step="any" value={priceForm.price} onChange={e=>setPriceForm({...priceForm,price:e.target.value})} required/></label><label>Price date<input type="date" value={priceForm.asOf} onChange={e=>setPriceForm({...priceForm,asOf:e.target.value})} required/></label><button className="ps-primary" type="submit">Save valuation</button></form><div className="ps-help">Valuations are manual and portfolio-specific. No market data is fetched or implied.</div></section></div>
 <section className="ps-panel"><div className="ps-panel-head"><div><div className="ps-kicker">HOLDINGS & PERFORMANCE</div><h2>{filter==="All portfolios"?"Consolidated holdings":filter+" holdings"}</h2></div><span>{holdings.length} positions</span></div><div className="ps-table-scroll"><table><thead><tr><th>Portfolio</th><th>Instrument</th><th>Shares</th><th>Net capital</th><th>Dividend</th><th>Manual price</th><th>Market value</th><th>Total P/L*</th></tr></thead><tbody>{holdings.map(h=><tr key={h.portfolio+h.symbol}><td>{h.portfolio}</td><td><strong>{h.symbol}</strong></td><td>{h.shares.toLocaleString("en-TZ")}</td><td>{money(h.netCapital)}</td><td>{money(h.dividends)}</td><td>{h.marketPrice===null?"—":money(h.marketPrice)}<small>{h.asOf??"No price recorded"}</small></td><td>{h.marketValue===null?"—":money(h.marketValue)}</td><td>{h.returnValue===null?"Awaiting price":money(h.returnValue)}</td></tr>)}</tbody></table></div>{holdings.length===0?<p className="ps-empty">No transactions yet. Record a purchase, sale or dividend to create holdings.</p>:null}<p className="ps-footnote">* Indicative unrealized result = manually valued holdings less net recorded capital plus dividends. It is not a tax calculation or audited return. Use the Money-weighted Returns module for dated cash-flow XIRR.</p></section>
 <section className="ps-panel"><div className="ps-panel-head"><div><div className="ps-kicker">PORTFOLIO COMPARISON</div><h2>Compare portfolio records</h2></div><span>{portfolios.length} portfolios</span></div><div className="ps-table-scroll"><table><thead><tr><th>Portfolio</th><th>Transactions</th><th>Net capital</th><th>Dividends</th><th>Net shares recorded</th></tr></thead><tbody>{portfolios.map(p=><tr key={p.name}><td><strong>{p.name}</strong></td><td>{p.transactions}</td><td>{money(p.netInvested)}</td><td>{money(p.dividends)}</td><td>{p.netShares.toLocaleString("en-TZ")}</td></tr>)}</tbody></table></div><p className="ps-footnote">Comparison uses recorded transactions only. It does not rank investment performance without complete dated cash flows and valuations.</p></section>
 <section className="ps-panel"><div className="ps-panel-head"><div><div className="ps-kicker">AUDITABLE REGISTER</div><h2>Transaction history</h2></div><button onClick={exportCsv} disabled={!transactions.length}>Export CSV</button></div><div className="ps-table-scroll"><table><thead><tr><th>Date</th><th>Portfolio</th><th>Type</th><th>Instrument</th><th>Quantity</th><th>Price / amount</th><th>Fees</th><th>Notes</th><th></th></tr></thead><tbody>{[...visible].reverse().map(t=><tr key={t.id}><td>{t.date}</td><td>{t.portfolio}</td><td><span className="ps-kind">{t.kind}</span></td><td>{t.symbol}</td><td>{t.quantity||"—"}</td><td>{money(t.price)}</td><td>{money(t.fees)}</td><td>{t.note||"—"}</td><td><button className="ps-delete" onClick={()=>setTransactions(old=>old.filter(x=>x.id!==t.id))} aria-label={"Delete "+t.kind+" "+t.symbol}>Delete</button></td></tr>)}</tbody></table></div>{visible.length===0?<p className="ps-empty">No transactions recorded for this portfolio.</p>:null}</section>
 <footer className="ps-footer"><span>{loaded?transactions.length+" locally saved transactions":"Loading local records…"}</span><span>Local browser storage · CSV export available</span></footer>
 </div></main>;
}
