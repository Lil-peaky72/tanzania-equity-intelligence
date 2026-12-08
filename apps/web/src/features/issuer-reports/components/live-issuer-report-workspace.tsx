"use client";

import Link from "next/link";
import { useCallback, useEffect, useMemo, useState, type FormEvent } from "react";
import { issuerReportApi, signInWithPassword, type ApprovedObservationDcfResponse, type ApprovedObservationRecord, type AuthSession, type CandidateRecord, type ReportWorkspace } from "../issuer-report-api";


type ParsedCsvCandidate = {concept_code:string;reported_label:string;value:string;locator:string;};
const CONCEPT_ALIASES:Array<[string,string[]]>=[
 ["REVENUE",["revenue","turnover","sales","total revenue","net sales"]],
 ["COST_OF_SALES",["cost of sales","cost of revenue","cost of goods sold","cost of services"]],
 ["GROSS_PROFIT",["gross profit"]],
 ["OPERATING_PROFIT",["operating profit","operating income","profit from operations"]],
 ["FINANCE_COSTS",["finance costs","finance expense","interest expense"]],
 ["PROFIT_BEFORE_TAX",["profit before tax","income before tax","profit before taxation"]],
 ["INCOME_TAX",["income tax expense","tax expense","income tax"]],
 ["NET_PROFIT",["profit for the year","profit for the period","net profit","net income","profit attributable to owners"]],
 ["TOTAL_ASSETS",["total assets"]],
 ["CURRENT_ASSETS",["current assets","total current assets"]],
 ["NON_CURRENT_ASSETS",["non-current assets","non current assets","total non-current assets"]],
 ["TOTAL_LIABILITIES",["total liabilities"]],
 ["CURRENT_LIABILITIES",["current liabilities","total current liabilities"]],
 ["NON_CURRENT_LIABILITIES",["non-current liabilities","non current liabilities"]],
 ["TOTAL_EQUITY",["total equity","shareholders' equity","equity attributable to owners"]],
 ["CASH_AND_CASH_EQUIVALENTS",["cash and cash equivalents","cash equivalents"]],
 ["OPERATING_CASH_FLOW",["net cash from operating activities","cash generated from operations","operating cash flow"]],
 ["INVESTING_CASH_FLOW",["net cash used in investing activities","investing cash flow"]],
 ["FINANCING_CASH_FLOW",["net cash from financing activities","financing cash flow"]],
 ["DIVIDENDS_PAID",["dividends paid","dividend"]],
 ["BASIC_EPS",["basic earnings per share","basic eps"]],
 ["DILUTED_EPS",["diluted earnings per share","diluted eps"]],
 ["DIVIDEND_PER_SHARE",["dividend per share","dps"]]
];
function parseCsvRows(input:string):string[][]{
 const delimiter=(input.split(/\r?\n/).find(line=>line.trim())??"").split(";").length>(input.split(/\r?\n/).find(line=>line.trim())??"").split(",").length?";":(input.split(/\r?\n/).find(line=>line.trim())??"").includes("\t")?"\t":",";
 const rows:string[][]=[];let row:string[]=[],cell="",quoted=false;
 for(let i=0;i<input.length;i++){const ch=input[i];if(ch==='"'){if(quoted&&input[i+1]==='"'){cell+='"';i++;}else quoted=!quoted;}else if(ch===delimiter&&!quoted){row.push(cell.trim());cell="";}else if((ch==="\n"||ch==="\r")&&!quoted){if(ch==="\r"&&input[i+1]==="\n")i++;row.push(cell.trim());if(row.some(v=>v.length))rows.push(row);row=[];cell="";}else cell+=ch;}
 row.push(cell.trim());if(row.some(v=>v.length))rows.push(row);return rows;
}
function mapCsvFinancialRows(input:string,targetYear:string):{candidates:ParsedCsvCandidate[];skipped:number;reason:string}{
 const rows=parseCsvRows(input);if(rows.length<2)return {candidates:[],skipped:0,reason:"CSV needs a header and at least one data row."};
 const headers=rows[0].map(v=>v.toLowerCase().replace(/[^a-z0-9]+/g," ").trim());
 const labelIndex=headers.findIndex(v=>/(account|description|line item|particular|financial statement item|caption|concept)/.test(v));
 const li=labelIndex<0?0:labelIndex;
 const numericColumns=headers.map((v,i)=>({v,i})).filter(({v,i})=>i!==li&&/(amount|value|current year|reported value|figure|balance|20\\d{2})/.test(v));
 const yearColumns=numericColumns.filter(({v})=>new RegExp("(^|\\\\D)"+targetYear+"($|\\\\D)").test(v));
 let vi=-1;
 if(yearColumns.length===1)vi=yearColumns[0].i;
 else if(yearColumns.length>1)return {candidates:[],skipped:0,reason:"More than one CSV column matches the report year. Rename headers to distinguish the intended reported amount."};
 else if(numericColumns.length===1)vi=numericColumns[0].i;
 else if(numericColumns.length>1)return {candidates:[],skipped:0,reason:"This CSV contains multiple year/amount columns but none clearly matches report year "+targetYear+". No comparative-year values were imported; use a matching year header or separate the periods."};
 else if(headers.length===2)vi=li===0?1:0;
 if(vi<0||vi===li)return {candidates:[],skipped:0,reason:"Could not identify one unambiguous amount column. Use a single 'Amount' column or a year-specific header matching report year "+targetYear+"."};
 const aliases=new Map<string,string>();for(const [code,names] of CONCEPT_ALIASES)for(const name of names)aliases.set(name,code);
 const candidates:ParsedCsvCandidate[]=[];let skipped=0;
 for(let i=1;i<rows.length;i++){const label=rows[i][li]??"";const raw=rows[i][vi]??"";if(!label||!raw){skipped++;continue;}
 const normalized=label.toLowerCase().replace(/[^a-z0-9]+/g," ").trim();const code=aliases.get(normalized);
 const numeric=raw.replace(/TZS|,/gi,"").replace(/\s/g,"").replace(/^\((.*)\)$/,"-$1");
 if(!code||!/^[-+]?(?:\d+\.?\d*|\.\d+)$/.test(numeric)){skipped++;continue;}
 candidates.push({concept_code:code,reported_label:label,value:numeric,locator:"CSV row "+(i+1)});
 }
 return {candidates,skipped,reason:candidates.length?"":"No recognized financial-statement labels with numeric values were found. Review the CSV headers and labels or enter unmatched items manually."};
}


type PdfFinancialCandidate = {concept_code:string;reported_label:string;value:string;locator:string;};
function pdfPageFromLocator(locator:string):number|null{const match=locator.match(/(?:OCR )?PDF page (\d+)/i);return match?Number(match[1]):null;}
function extractionQuality(locator:string):{label:string;detail:string}{
 const confidence=locator.match(/page OCR confidence (\d+(?:\.\d+)?)/i);
 if(confidence){const score=Number(confidence[1]);return {label:(score<50?"Low":score<75?"Moderate":"Higher")+" OCR page signal ("+Math.round(score)+"/100)",detail:"Tesseract page-level confidence, not a probability that this individual value is correct."};}
 if(/OCR PDF page/i.test(locator))return {label:"OCR · confidence unavailable",detail:"The OCR engine did not return a usable page confidence."};
 if(/PDF page/i.test(locator))return {label:"Selectable PDF text · unscored",detail:"Native text extraction does not generate a confidence score."};
 return {label:"Manual / CSV source",detail:"Verify the original source locator."};
}
type PdfTextItem = {str:string;transform:number[];width:number;};
function mapPdfFinancialLine(line:string,locator:string):PdfFinancialCandidate|null{
 const normalized=line.toLowerCase().replace(/[^a-z0-9]+/g," ").trim();
 let match:[string,string]|undefined;
 for(const [code,names] of CONCEPT_ALIASES)for(const label of names){
  const escaped=label.replace(/[.*+?^${}()|[\]\\]/g,"\\$&").replace(/\s+/g,"\\s+");
  if(new RegExp("(^|\\b)"+escaped+"($|\\b)","i").test(normalized)&&(!match||label.length>match[0].length))match=[label,code];
 }
 if(!match)return null;
 const labelAt=normalized.indexOf(match[0]);
 const rawTail=line.slice(Math.min(line.length,labelAt+match[0].length));
 const tokens=rawTail.match(/\(?-?\s*(?:TZS\s*)?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?\s*\)?/gi)??[];
 if(tokens.length!==1)return null;
 const raw=tokens[0]?.trim();if(!raw)return null;
 const numeric=raw.replace(/TZS|,/gi,"").replace(/\s/g,"").replace(/^\((.*)\)$/,"-$1");
 if(!/^[-+]?(?:\d+\.?\d*|\.\d+)$/.test(numeric))return null;
 return {concept_code:match[1],reported_label:match[0],value:numeric,locator};
}
async function extractPdfFinancialRows(file:File,runOcr:boolean):Promise<{candidates:PdfFinancialCandidate[];pages:number;skipped:number;ocrPages:number;reason:string}>{
 const pdfjs=await import("pdfjs-dist/legacy/build/pdf.mjs");
 pdfjs.GlobalWorkerOptions.workerSrc=new URL("pdfjs-dist/legacy/build/pdf.worker.mjs",import.meta.url).toString();
 const document=await pdfjs.getDocument({data:new Uint8Array(await file.arrayBuffer())}).promise;
 const pageCount=document.numPages;if(pageCount>300){await document.destroy();throw new Error("PDF extraction is limited to 300 pages per report.");}
 const candidates:PdfFinancialCandidate[]=[];let skipped=0,ocrPages=0;
 let ocrWorker:Awaited<ReturnType<typeof import("tesseract.js")["createWorker"]>>|null=null;
 try{
  if(runOcr){const tesseract=await import("tesseract.js");ocrWorker=await tesseract.createWorker("eng");}
  for(let pageNo=1;pageNo<=pageCount;pageNo++){
   const page=await document.getPage(pageNo);const content=await page.getTextContent();
   const items=(content.items as PdfTextItem[]).filter(item=>typeof item.str==="string"&&item.str.trim()&&Array.isArray(item.transform));
   const rows:Array<{y:number;items:PdfTextItem[]}>=[];
   for(const item of items){const y=item.transform[5];let row=rows.find(r=>Math.abs(r.y-y)<=3);if(!row){row={y,items:[]};rows.push(row);}row.items.push(item);}
   rows.sort((a,b)=>b.y-a.y);
   let pageFound=0;
   for(const row of rows){
    const cells=row.items.sort((a,b)=>a.transform[4]-b.transform[4]);
    const line=cells.map(x=>x.str.trim()).filter(Boolean).join(" ").replace(/\s+/g," ").trim();
    const candidate=mapPdfFinancialLine(line,"PDF page "+pageNo+" · "+line.slice(0,180));
    if(candidate){candidates.push(candidate);pageFound++;}else if(line)skipped++;
   }
   if(runOcr&&pageFound===0&&ocrWorker){
    const viewport=page.getViewport({scale:1.65});
    const canvas=globalThis.document.createElement("canvas");canvas.width=Math.ceil(viewport.width);canvas.height=Math.ceil(viewport.height);
    const context=canvas.getContext("2d");if(!context)throw new Error("This browser could not create a PDF rendering surface for OCR.");
    await page.render({canvasContext:context,viewport}).promise;
    const result=await ocrWorker.recognize(canvas);
    const pageConfidence=Number.isFinite(result.data.confidence)?Math.max(0,Math.min(100,result.data.confidence)):null;
    const confidenceNote=pageConfidence===null?" · page OCR confidence unavailable":" · page OCR confidence "+Math.round(pageConfidence)+"/100";
    const lines=result.data.text.split(/\r?\n/).map(line=>line.trim()).filter(Boolean);
    for(const line of lines){const candidate=mapPdfFinancialLine(line,"OCR PDF page "+pageNo+confidenceNote+" · "+line.slice(0,180));if(candidate)candidates.push(candidate);else skipped++;}
    ocrPages++;canvas.width=0;canvas.height=0;
   }
   page.cleanup();
  }
 }finally{if(ocrWorker)await ocrWorker.terminate();await document.destroy();}
 const unique=new Map<string,PdfFinancialCandidate>();for(const c of candidates)unique.set(c.concept_code+"|"+c.locator, c);
 const result=[...unique.values()];
 return {candidates:result,pages:pageCount,skipped,ocrPages,reason:result.length?"":"No recognized financial rows were found. If this is a scanned document, enable OCR; otherwise verify the PDF contains selectable financial-statement text."};
}

const fieldClass = "live-issuer-field";

export function LiveIssuerReportWorkspace() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [session, setSession] = useState<AuthSession | null>(null);
  const [reports, setReports] = useState<Awaited<ReturnType<typeof issuerReportApi.listReports>>>([]);
  const [reportId, setReportId] = useState("");
  const [workspace, setWorkspace] = useState<ReportWorkspace | null>(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const [validations, setValidations] = useState<Record<string, { id: string; result: string }>>({});
  const [revisions, setRevisions] = useState<Record<string, string>>({});
  const [approved, setApproved] = useState<ApprovedObservationRecord[]>([]);
  const [valuationResult, setValuationResult] = useState<ApprovedObservationDcfResponse | null>(null);
  const [sourcePdfUrl, setSourcePdfUrl] = useState<string | null>(null);
  const [sourcePreviewPage, setSourcePreviewPage] = useState(1);
  useEffect(() => () => { if (sourcePdfUrl) URL.revokeObjectURL(sourcePdfUrl); }, [sourcePdfUrl]);

  const withSession = useCallback(async <T,>(action: (token: string) => Promise<T>) => {
    if (!session) throw new Error("Sign in again to continue.");
    return action(session.access_token);
  }, [session]);

  const refreshReports = useCallback(async (token: string) => {
    const rows = await issuerReportApi.listReports(token);
    setReports(rows);
    return rows;
  }, []);

  const loadWorkspace = useCallback(async (id: string, token = session?.access_token) => {
    if (!token || !id) return;
    const result = await issuerReportApi.getWorkspace(token, id);
    const histories = await Promise.all(
      result.candidates.map(async candidate => ({
        candidateId: candidate.id,
        validations: await issuerReportApi.listValidations(token, candidate.id),
        revisions: await issuerReportApi.listRevisions(token, candidate.id),
      })),
    );
    const nextValidations: Record<string, { id: string; result: string }> = {};
    const nextRevisions: Record<string, string> = {};
    for (const history of histories) {
      const latestValidation = history.validations[history.validations.length - 1];
      const latestRevision = history.revisions[history.revisions.length - 1];
      if (latestRevision) nextRevisions[history.candidateId] = latestRevision.id;
      const validationMatchesCurrentRevision =
        (latestValidation?.revision_id ?? null) === (latestRevision?.id ?? null);
      if (latestValidation && validationMatchesCurrentRevision) {
        nextValidations[history.candidateId] = { id: latestValidation.id, result: latestValidation.result };
      }
    }
    setWorkspace(result);
    setReportId(id);
    setValidations(nextValidations);
    setRevisions(nextRevisions);
    setApproved([]);
    setValuationResult(null);
  }, [session]);

  async function handleSignIn(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true); setError(""); setNotice("");
    try {
      const next = await signInWithPassword(email.trim(), password);
      setSession(next);
      const rows = await refreshReports(next.access_token);
      if (rows.length) await loadWorkspace(rows[0].id, next.access_token);
      setNotice("Signed in. Issuer reports are loaded from the authenticated API.");
      setPassword("");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Sign-in failed.");
    } finally { setBusy(false); }
  }

  async function handleCreateReport(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    setBusy(true); setError(""); setNotice("");
    try {
      const report = await withSession(token => issuerReportApi.createReport(token, {
        issuer_code: String(data.get("issuer_code")).trim().toUpperCase(),
        title: String(data.get("title")).trim(),
        period_type: String(data.get("period_type")) as "annual" | "interim" | "quarter",
        period_start: String(data.get("period_start")),
        period_end: String(data.get("period_end")),
        consolidation_scope: String(data.get("consolidation_scope")) as "consolidated" | "separate" | "unknown",
        reporting_currency: String(data.get("reporting_currency")).trim().toUpperCase(),
      }));
      const rows = await withSession(token => refreshReports(token));
      setReports(rows);
      await withSession(token => loadWorkspace(report.id, token));
      setNotice("Issuer report registered in durable workflow storage.");
    } catch (cause) { setError(cause instanceof Error ? cause.message : "Could not register report."); }
    finally { setBusy(false); }
  }

  async function handleUpload(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!workspace) return;
    const data = new FormData(event.currentTarget);
    const file = data.get("file");
    if (!(file instanceof File) || !file.size) { setError("Choose a PDF or CSV file."); return; }
    if (file.size > 50 * 1024 * 1024) { setError("The evidence file must be 50 MB or smaller."); return; }
    const mediaType = file.type === "application/pdf" || file.type === "text/csv"
      ? file.type : file.name.toLowerCase().endsWith(".csv") ? "text/csv"
      : file.name.toLowerCase().endsWith(".pdf") ? "application/pdf" : "";
    if (!mediaType) { setError("Only PDF and UTF-8 CSV evidence is accepted."); return; }
    setBusy(true); setError(""); setNotice("");
    try {
      await withSession(token => issuerReportApi.uploadEvidence(token, workspace.report.id, file, {
        source_name: String(data.get("source_name")).trim(),
        title: String(data.get("title")).trim(),
        retrieved_at: new Date().toISOString(),
        published_at: data.get("published_at") ? new Date(String(data.get("published_at"))).toISOString() : undefined,
        source_url: String(data.get("source_url") || "") || undefined,
      }));
      await withSession(token => loadWorkspace(workspace.report.id, token));
      setNotice("Evidence uploaded, malware-scanned and registered with a server-computed SHA-256.");

    } catch (cause) { setError(cause instanceof Error ? cause.message : "Evidence upload failed."); }
    finally { setBusy(false); }
  }

  async function handleExtraction(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!workspace) return;
    const data = new FormData(event.currentTarget);
    const now = new Date().toISOString();
    setBusy(true); setError(""); setNotice("");
    try {
      await withSession(token => issuerReportApi.recordExtractionRun(token, workspace.report.id, {
        evidence_artifact_id: String(data.get("evidence_artifact_id")),
        method: "manual", extractor_name: "manual-entry", extractor_version: "1",
        status: "completed", started_at: now, completed_at: now,
      }));
      await withSession(token => loadWorkspace(workspace.report.id, token));
      setNotice("Manual extraction run recorded. Add statement candidates next.");

    } catch (cause) { setError(cause instanceof Error ? cause.message : "Could not record extraction run."); }
    finally { setBusy(false); }
  }


  async function handleCsvExtraction(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();if(!workspace)return;
    const data=new FormData(event.currentTarget);const file=data.get("csv_file");
    if(!(file instanceof File)||!file.size){setError("Choose a CSV file to extract.");return;}
    if(file.size>10*1024*1024){setError("CSV extraction is limited to 10 MB per file.");return;}
    const evidenceId=String(data.get("evidence_artifact_id")??"");
    if(!evidenceId){setError("Select the already-uploaded CSV evidence record so extraction remains linked to its source.");return;}
    setBusy(true);setError("");setNotice("");
    try{
      const parsed=mapCsvFinancialRows(await file.text(),workspace.report.period_end.slice(0,4));
      if(!parsed.candidates.length)throw new Error(parsed.reason);
      const now=new Date().toISOString();
      const run=await withSession(token=>issuerReportApi.recordExtractionRun(token,workspace.report.id,{
        evidence_artifact_id:evidenceId,method:"csv_import",extractor_name:"tei-financial-csv-rules",extractor_version:"1.0.0",
        status:"completed",started_at:now,completed_at:now,
      }));
      await withSession(token=>issuerReportApi.recordCandidates(token,run.id,parsed.candidates.map(item=>({
        concept_code:item.concept_code,period_start:workspace.report.period_start,period_end:workspace.report.period_end,
        value:item.value, currency_code:workspace.report.reporting_currency,unit:"currency",scale:String(data.get("scale")||"units"),
        reported_label:item.reported_label,locator:item.locator,
      }))));
      await withSession(token=>loadWorkspace(workspace.report.id,token));
      setNotice("CSV extraction created "+parsed.candidates.length+" unreviewed candidates; "+parsed.skipped+" rows were skipped (unmapped labels, headers or non-numeric values). Confirm units and scale, then validate and independently review each candidate.");
      event.currentTarget.reset();
    }catch(cause){setError(cause instanceof Error?cause.message:"CSV extraction failed.");}
    finally{setBusy(false);}
  }


  async function handlePdfExtraction(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();if(!workspace)return;
    const data=new FormData(event.currentTarget);const file=data.get("pdf_file");
    if(!(file instanceof File)||!file.size){setError("Choose a PDF annual report.");return;}
    if(file.size>25*1024*1024){setError("PDF text extraction is limited to 25 MB per file.");return;}
    const evidenceId=String(data.get("evidence_artifact_id")??"");
    if(!evidenceId){setError("Upload and select the original PDF evidence record first.");return;}
    const evidence=workspace.evidence.find(item=>item.id===evidenceId);
    if(!evidence){setError("The selected PDF evidence does not belong to this report.");return;}
    setBusy(true);setError("");setNotice("");
    try{
      const digest=await crypto.subtle.digest("SHA-256",await file.arrayBuffer());
      const fileSha256=Array.from(new Uint8Array(digest),byte=>byte.toString(16).padStart(2,"0")).join("");
      if(fileSha256.toLowerCase()!==evidence.sha256.toLowerCase())throw new Error("The selected PDF does not match the registered evidence file hash. Choose the exact original file that was uploaded.");
      const parsed=await extractPdfFinancialRows(file,data.get("run_ocr")==="on");
      setSourcePdfUrl(URL.createObjectURL(file));
      setSourcePreviewPage(1);
      if(!parsed.candidates.length)throw new Error(parsed.reason);
      const now=new Date().toISOString();
      const run=await withSession(token=>issuerReportApi.recordExtractionRun(token,workspace.report.id,{
        evidence_artifact_id:evidenceId,method:data.get("run_ocr")==="on"?"ocr":"pdf_text",extractor_name:data.get("run_ocr")==="on"?"tei-pdfjs-tesseract-hybrid":"tei-pdf-text-table-rules",extractor_version:"1.1.0",
        status:"completed",started_at:now,completed_at:now,
      }));
      await withSession(token=>issuerReportApi.recordCandidates(token,run.id,parsed.candidates.map(item=>({
        concept_code:item.concept_code,period_start:workspace.report.period_start,period_end:workspace.report.period_end,
        value:item.value,currency_code:workspace.report.reporting_currency,unit:"currency",
        scale:String(data.get("scale")||"units"),reported_label:item.reported_label,locator:item.locator,
      }))));
      await withSession(token=>loadWorkspace(workspace.report.id,token));
      setNotice("PDF extraction scanned "+parsed.pages+" pages ("+parsed.ocrPages+" scanned pages OCR-processed) and created "+parsed.candidates.length+" unreviewed candidates; "+parsed.skipped+" rows were not mapped. Verify every amount, comparative-year column, unit and scale against the PDF before validation.");
      event.currentTarget.reset();
    }catch(cause){setError(cause instanceof Error?cause.message:"PDF extraction failed.");}
    finally{setBusy(false);}
  }

  async function handleCandidate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!workspace) return;
    const data = new FormData(event.currentTarget);
    const rawValue = String(data.get("value") ?? "").trim();
    const missingReason = String(data.get("missing_reason") ?? "").trim();
    if (!rawValue && !missingReason) { setError("Enter a value, including 0, or explain why the value is missing."); return; }
    setBusy(true); setError(""); setNotice("");
    try {
      await withSession(token => issuerReportApi.recordCandidates(token, String(data.get("run_id")), [{
        concept_code: String(data.get("concept_code")).trim().toUpperCase(),
        period_start: String(data.get("period_start")),
        period_end: String(data.get("period_end")),
        value: rawValue || null,
        missing_reason: missingReason || undefined,
        currency_code: String(data.get("currency_code") || "") || undefined,
        unit: String(data.get("unit")).trim(),
        scale: String(data.get("scale")).trim(),
        reported_label: String(data.get("reported_label")).trim(),
        locator: String(data.get("locator")).trim(),
      }]));
      await withSession(token => loadWorkspace(workspace.report.id, token));
      setNotice("Unreviewed candidate recorded with its source evidence lineage.");

    } catch (cause) { setError(cause instanceof Error ? cause.message : "Candidate submission failed."); }
    finally { setBusy(false); }
  }

  async function validate(candidateId: string, revisionId?: string) {
    if (!workspace) return;
    setBusy(true); setError(""); setNotice("");
    try {
      const result = await withSession(token => issuerReportApi.validateCandidate(token, candidateId, revisionId));
      setValidations(current => ({ ...current, [candidateId]: result }));
      setNotice(`Validation saved: ${result.result}. Validation does not approve the value.`);
    } catch (cause) { setError(cause instanceof Error ? cause.message : "Validation failed."); }
    finally { setBusy(false); }
  }

  async function revise(event: FormEvent<HTMLFormElement>, candidate: CandidateRecord) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    setBusy(true); setError(""); setNotice("");
    try {
      const result = await withSession(token => issuerReportApi.reviseCandidate(token, candidate.id, {
        value: String(data.get("value")).trim() || null,
        missing_reason: String(data.get("missing_reason") || "") || undefined,
        reported_label: String(data.get("reported_label")).trim(),
        locator: String(data.get("locator")).trim(),
        reason: String(data.get("reason")).trim(),
      }));
      setRevisions(current => ({ ...current, [candidate.id]: result.id }));
      setValidations(current => { const next = { ...current }; delete next[candidate.id]; return next; });
      setNotice("Revision saved. Validate this exact revision before maker-checker review.");

    } catch (cause) { setError(cause instanceof Error ? cause.message : "Revision failed."); }
    finally { setBusy(false); }
  }

  async function review(candidateId: string, decision: "approved" | "rejected") {
    const validation = validations[candidateId];
    if (!validation) { setError("Validate the candidate or revision before review."); return; }
    const reason = decision === "rejected" ? window.prompt("Reason for rejection?") ?? "" : undefined;
    if (decision === "rejected" && !(reason ?? "").trim()) return;
    setBusy(true); setError(""); setNotice("");
    try {
      await withSession(token => issuerReportApi.reviewCandidate(token, candidateId, validation.id, decision, reason));
      await withSession(token => loadWorkspace(workspace!.report.id, token));
      setNotice(`Final review decision recorded: ${decision}.`);
    } catch (cause) { setError(cause instanceof Error ? cause.message : "Review decision failed."); }
    finally { setBusy(false); }
  }

  async function loadApproved() {
    if (!workspace) return;
    setBusy(true); setError(""); setValuationResult(null);
    try {
      const rows = await withSession(token => issuerReportApi.approvedObservations(token, workspace.report.id));
      setApproved(rows);
    } catch (cause) { setError(cause instanceof Error ? cause.message : "Could not load approved observations."); }
    finally { setBusy(false); }
  }

  async function calculateApprovedDcf(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!workspace || !approved.length) return;
    const data = new FormData(event.currentTarget);
    const growthRates = String(data.get("forecast_growth_rates") ?? "")
      .split(",").map(value => value.trim()).filter(Boolean);
    const decimalPattern = /^-?(?:\d+(?:\.\d*)?|\.\d+)$/;
    const wacc = String(data.get("wacc") ?? "").trim();
    const terminalGrowthRate = String(data.get("terminal_growth_rate") ?? "").trim();
    if (!growthRates.length || growthRates.some(value => !decimalPattern.test(value))) {
      setError("Enter one or more annual growth rates as decimal fractions, for example 0.10, 0.08, 0.05.");
      return;
    }
    if (!decimalPattern.test(wacc) || !decimalPattern.test(terminalGrowthRate)) {
      setError("WACC and terminal growth must be decimal fractions, for example 0.15 and 0.04.");
      return;
    }
    setBusy(true); setError(""); setNotice(""); setValuationResult(null);
    try {
      const result = await withSession(token => issuerReportApi.calculateApprovedDcf(token, workspace.report.id, {
        period_start: workspace.report.period_start,
        period_end: workspace.report.period_end,
        valuation_date: String(data.get("valuation_date")),
        currency_code: workspace.report.reporting_currency,
        monetary_unit: String(data.get("monetary_unit")).trim(),
        share_unit: String(data.get("share_unit")).trim(),
        free_cash_flow_concept_code: String(data.get("free_cash_flow_concept_code")),
        net_debt_concept_code: String(data.get("net_debt_concept_code")),
        diluted_shares_concept_code: String(data.get("diluted_shares_concept_code")),
        forecast_growth_rates: growthRates,
        wacc,
        terminal_growth_rate: terminalGrowthRate,
      }));
      setValuationResult(result);
      setNotice("DCF calculated from currently approved observations. Source lineage and calculation fingerprints are attached.");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Approved-observation DCF calculation failed.");
    } finally { setBusy(false); }
  }

  const selectedReport = useMemo(() => reports.find(item => item.id === reportId), [reports, reportId]);
  const approvedConceptCodes = useMemo(() => Array.from(new Set(approved.map(item => item.concept_code))).sort(), [approved]);

  if (!session) {
    return (
      <main className="live-issuer-shell">
        <header className="live-issuer-header"><Link href="/">TEI</Link><span>ISSUER WORKFLOW</span></header>
        <section className="live-issuer-card live-issuer-auth">
          <span className="live-issuer-kicker">AUTHENTICATED RESEARCH</span>
          <h1>Issuer report workspace</h1>
          <p>Sign in with your Supabase account. Your assigned issuer roles determine which reports and workflow actions you can access.</p>
          <form onSubmit={handleSignIn}>
            <label className={fieldClass}>Email<input type="email" autoComplete="username" required value={email} onChange={event => setEmail(event.target.value)} /></label>
            <label className={fieldClass}>Password<input type="password" autoComplete="current-password" required value={password} onChange={event => setPassword(event.target.value)} /></label>
            <button className="live-issuer-primary" disabled={busy}>{busy ? "Signing in…" : "Sign in securely"}</button>
          </form>
          <p className="live-issuer-muted">The access token stays in memory in this browser tab. Refreshing the page requires signing in again.</p>
          <ConfigNotice />
          <Feedback error={error} notice={notice} />
        </section>
      </main>
    );
  }

  return (
    <main className="live-issuer-shell">
      <header className="live-issuer-header"><Link href="/">TEI</Link><span>ISSUER WORKFLOW</span><span className="live-issuer-user">{session.user.email ?? session.user.id} · <button onClick={() => { setSession(null); setWorkspace(null); setReports([]); }}>Sign out</button></span></header>
      <div className="live-issuer-content">
        <header className="live-issuer-title"><div><span className="live-issuer-kicker">EVIDENCE-FIRST RESEARCH</span><h1>Issuer report workflow</h1><p>Report intake → evidence → extraction → candidates → validation → independent approval.</p></div><span className="live-issuer-live">LIVE API</span></header>
        <Feedback error={error} notice={notice} />
        <section className="live-issuer-card">
          <h2>Reports you can access</h2>
          <div className="live-issuer-row">
            <select value={reportId} onChange={event => { setReportId(event.target.value); void loadWorkspace(event.target.value); }}>
              <option value="">Select a report</option>
              {reports.map(report => <option key={report.id} value={report.id}>{report.issuer_code} · {report.title} · {report.period_end}</option>)}
            </select>
            <button className="live-issuer-secondary" disabled={!reportId || busy} onClick={() => void loadWorkspace(reportId)}>Refresh</button>
          </div>
          {selectedReport ? <p className="live-issuer-muted">Report ID: <code>{selectedReport.id}</code></p> : null}
        </section>

        <section className="live-issuer-card">
          <h2>Register an issuer report</h2>
          <form className="live-issuer-grid" onSubmit={handleCreateReport}>
            <label className={fieldClass}>Issuer code<input name="issuer_code" placeholder="TBL" required maxLength={32} /></label>
            <label className={fieldClass}>Report title<input name="title" placeholder="Annual report 2025" required /></label>
            <label className={fieldClass}>Period type<select name="period_type"><option value="annual">Annual</option><option value="interim">Interim</option><option value="quarter">Quarter</option></select></label>
            <label className={fieldClass}>Reporting currency<input name="reporting_currency" defaultValue="TZS" pattern="[A-Z]{3}" required /></label>
            <label className={fieldClass}>Period start<input name="period_start" type="date" required /></label>
            <label className={fieldClass}>Period end<input name="period_end" type="date" required /></label>
            <label className={fieldClass}>Consolidation scope<select name="consolidation_scope"><option value="unknown">Unknown</option><option value="consolidated">Consolidated</option><option value="separate">Separate</option></select></label>
            <button className="live-issuer-primary" disabled={busy}>Register report</button>
          </form>
        </section>

        {workspace ? <>
          <section className="live-issuer-card">
            <div className="live-issuer-section-heading"><div><span className="live-issuer-kicker">{workspace.report.issuer_code} · {workspace.report.reporting_currency}</span><h2>{workspace.report.title}</h2><p>{workspace.report.period_start} to {workspace.report.period_end} · {workspace.report.consolidation_scope}</p></div><span className="live-issuer-status">{workspace.derived_status.replaceAll("_", " ")}</span></div>
            <div className="live-issuer-metrics"><span>{workspace.counts.evidence} evidence files</span><span>{workspace.counts.extraction_runs} extraction runs</span><span>{workspace.counts.candidates} candidates</span></div>
          </section>

          <section className="live-issuer-card">
            <h2>1 · Preserve source evidence</h2>
            <form className="live-issuer-grid" onSubmit={handleUpload}>
              <label className={fieldClass}>Source organisation<input name="source_name" required defaultValue={workspace.report.issuer_code} /></label>
              <label className={fieldClass}>Document title<input name="title" required placeholder="Annual report 2025" /></label>
              <label className={fieldClass}>Publication date<input name="published_at" type="datetime-local" /></label>
              <label className={fieldClass}>Source URL<input name="source_url" type="url" placeholder="https://" /></label>
              <label className={fieldClass}>Original PDF or CSV<input name="file" type="file" accept=".pdf,.csv,application/pdf,text/csv" required /></label>
              <button className="live-issuer-primary" disabled={busy}>Upload, scan and preserve</button>
            </form>
            <div className="live-issuer-list">{workspace.evidence.map(item => <article key={item.id}><div><strong>{item.title}</strong><small>{item.source_name} · {item.media_type} · {item.byte_size.toLocaleString()} bytes</small><small>SHA-256: <code>{item.sha256}</code></small></div><span>{item.rights_status}</span></article>)}</div>
            <p className="live-issuer-muted">Evidence rights remain unassessed until explicitly reviewed. Upload is blocked if private storage or malware scanning is unavailable.</p>
          </section>

          <section className="live-issuer-card">
            <h2>2 · Record extraction</h2>
            <form className="live-issuer-grid" onSubmit={handleExtraction}>
              <label className={fieldClass}>Evidence file<select name="evidence_artifact_id" required>{workspace.evidence.map(item => <option key={item.id} value={item.id}>{item.title} · {item.id.slice(0, 8)}</option>)}</select></label>
              <button className="live-issuer-primary" disabled={busy || !workspace.evidence.length}>Record manual extraction run</button>
            </form>
            <div className="live-issuer-list">{workspace.extraction_runs.map(run => <article key={run.id}><div><strong>{run.method} extraction</strong><small>{run.id}</small></div><span>{run.status}</span></article>)}</div>
          </section>

          <section className="live-issuer-card">
            <h2>3 · Automated CSV statement extraction</h2>
            <p className="live-issuer-muted">Import a structured CSV export from an annual report or spreadsheet. TEI maps recognized financial line labels to standard concepts and creates unreviewed candidates with row-level source locators. It does not guess unknown labels or silently approve values.</p>
            <form className="live-issuer-grid" onSubmit={handleCsvExtraction}>
              <label className={fieldClass}>Original CSV evidence record<select name="evidence_artifact_id" required defaultValue=""><option value="" disabled>Select uploaded CSV evidence</option>{workspace.evidence.filter(item=>item.media_type==="text/csv").map(item=><option key={item.id} value={item.id}>{item.title} · {item.id.slice(0,8)}</option>)}</select></label>
              <label className={fieldClass}>CSV file to parse<input name="csv_file" type="file" accept=".csv,text/csv" required /></label>
              <label className={fieldClass}>Values are reported in<select name="scale" defaultValue="units"><option value="units">Units</option><option value="thousands">Thousands</option><option value="millions">Millions</option><option value="billions">Billions</option></select></label>
              <button className="live-issuer-primary" disabled={busy||!workspace.evidence.some(item=>item.media_type==="text/csv")}>Extract recognized financial rows</button>
            </form>
            <p className="live-issuer-muted">Supported mappings include revenue, cost of sales, gross and operating profit, profit before tax, net profit, assets, liabilities, equity, cash flows, EPS and dividends. The importer selects a uniquely labelled column matching the issuer report year. If multiple year columns exist but none matches the report year unambiguously, it stops rather than importing a comparative figure. Values are imported as currency units; confirm scale before validation. PDF text extraction and scanned-document OCR are handled separately.</p>
          </section>

          <section className="live-issuer-card">
            <h2>4 · PDF annual-report text extraction</h2>
            <p className="live-issuer-muted">Extract selectable PDF text and reconstruct statement rows using text positions. Recognized values become unreviewed candidates with page and row references. For scanned pages, enable OCR below. OCR runs locally in this browser and may take several minutes.</p>
            <form className="live-issuer-grid" onSubmit={handlePdfExtraction}>
              <label className={fieldClass}>Original PDF evidence record<select name="evidence_artifact_id" required defaultValue=""><option value="" disabled>Select uploaded PDF evidence</option>{workspace.evidence.filter(item=>item.media_type==="application/pdf").map(item=><option key={item.id} value={item.id}>{item.title} · {item.id.slice(0,8)}</option>)}</select></label>
              <label className={fieldClass}>PDF file to parse<input name="pdf_file" type="file" accept="application/pdf,.pdf" required /></label>
              <label className={fieldClass}>Scanned-page OCR<input type="checkbox" name="run_ocr" />Run OCR on pages without extractable text (slower; uses this device)</label>
              <label className={fieldClass}>Values are reported in<select name="scale" defaultValue="millions"><option value="units">Units</option><option value="thousands">Thousands</option><option value="millions">Millions</option><option value="billions">Billions</option></select></label>
              <button className="live-issuer-primary" disabled={busy||!workspace.evidence.some(item=>item.media_type==="application/pdf")}>Extract PDF statement rows</button>
            </form>
            <p className="live-issuer-muted">Supported labels include revenue, cost of sales, gross and operating profit, profit before tax, net profit, assets, liabilities, equity, cash flows, EPS and dividends. The parser imports a recognized PDF row only when exactly one numeric amount follows its label. Rows containing multiple numeric values (often comparative years or note references) are skipped rather than guessing which period is current; enter those rows manually after checking the source. When enabled, scanned pages are rendered in-browser and processed with English OCR; processing time depends on page count and device speed.</p>
          </section>

          <section className="live-issuer-card">
            <h2>5 · Enter statement candidates</h2>
            <form className="live-issuer-grid" onSubmit={handleCandidate}>
              <label className={fieldClass}>Extraction run<select name="run_id" required>{workspace.extraction_runs.map(run => <option key={run.id} value={run.id}>{run.status} · {run.id.slice(0, 8)}</option>)}</select></label>
              <label className={fieldClass}>Concept code<input name="concept_code" placeholder="REVENUE" required pattern="[A-Za-z][A-Za-z0-9_.-]{1,63}" /></label>
              <label className={fieldClass}>Reported label<input name="reported_label" placeholder="Revenue" required /></label>
              <label className={fieldClass}>Numeric value<input name="value" type="number" step="any" /></label>
              <label className={fieldClass}>Missing-value reason<input name="missing_reason" placeholder="Required only if no numeric value" /></label>
              <label className={fieldClass}>Currency<input name="currency_code" defaultValue={workspace.report.reporting_currency} /></label>
              <label className={fieldClass}>Unit<input name="unit" defaultValue="currency" required /></label>
              <label className={fieldClass}>Scale<input name="scale" defaultValue="millions" required /></label>
              <label className={fieldClass}>Source locator<input name="locator" placeholder="Page 18, income statement" required /></label>
              <label className={fieldClass}>Period start<input name="period_start" type="date" defaultValue={workspace.report.period_start} required /></label>
              <label className={fieldClass}>Period end<input name="period_end" type="date" defaultValue={workspace.report.period_end} required /></label>
              <button className="live-issuer-primary" disabled={busy || !workspace.extraction_runs.length}>Save unreviewed candidate</button>
            </form>
          </section>

          <section className="live-issuer-card">
            <h2>6 · Validate and independently review</h2>
            {sourcePdfUrl ? <div className="live-issuer-source-preview"><div className="live-issuer-section-heading"><div><strong>Original PDF source verification</strong><p className="live-issuer-muted">Temporary local preview of the exact hash-verified file selected for the latest PDF extraction. Check the cited page, line item, comparative column and units before validation.</p></div><label className={fieldClass}>Page<input type="number" min="1" max="300" value={sourcePreviewPage} onChange={event=>setSourcePreviewPage(Math.max(1,Math.min(300,Number(event.target.value)||1)))}/></label></div><iframe title={"Original PDF page "+sourcePreviewPage} src={sourcePdfUrl+"#page="+sourcePreviewPage+"&toolbar=1&navpanes=0"} style={{width:"100%",height:"min(70vh,760px)",border:"1px solid var(--border, #888)",borderRadius:8}} /></div> : null}
            {workspace.candidates.length ? <div className="live-issuer-list">{workspace.candidates.map(candidate => <article className="live-issuer-candidate" key={candidate.id}>
              <div><strong>{candidate.reported_label} · {candidate.concept_code}</strong><small>{candidate.value ?? candidate.missing_reason} · {candidate.currency_code ?? "No currency"} · {candidate.source.locator}</small><small>{extractionQuality(candidate.source.locator).label} — {extractionQuality(candidate.source.locator).detail}</small>{pdfPageFromLocator(candidate.source.locator) && sourcePdfUrl ? <button type="button" className="live-issuer-secondary" onClick={() => setSourcePreviewPage(pdfPageFromLocator(candidate.source.locator) ?? 1)}>View source page {pdfPageFromLocator(candidate.source.locator)}</button> : null}<small>Candidate ID: {candidate.id}</small></div>
              <div className="live-issuer-actions">
                <button className="live-issuer-secondary" disabled={busy} onClick={() => void validate(candidate.id, revisions[candidate.id])}>Validate {revisions[candidate.id] ? "revision" : "candidate"}</button>
                {validations[candidate.id] ? <span className="live-issuer-validation">{validations[candidate.id].result}</span> : null}
                <button className="live-issuer-primary" disabled={busy || !validations[candidate.id] || validations[candidate.id].result === "failed"} onClick={() => void review(candidate.id, "approved")}>Approve</button>
                <button className="live-issuer-secondary" disabled={busy || !validations[candidate.id]} onClick={() => void review(candidate.id, "rejected")}>Reject</button>
              </div>
              <details><summary>Revise candidate</summary><form className="live-issuer-grid" onSubmit={event => void revise(event, candidate)}>
                <label className={fieldClass}>Revised value<input name="value" type="number" step="any" defaultValue={candidate.value == null ? "" : String(candidate.value)} /></label>
                <label className={fieldClass}>Missing reason<input name="missing_reason" /></label>
                <label className={fieldClass}>Reported label<input name="reported_label" defaultValue={candidate.reported_label} required /></label>
                <label className={fieldClass}>Source locator<input name="locator" defaultValue={candidate.source.locator} required /></label>
                <label className={fieldClass}>Reason for revision<input name="reason" minLength={10} required /></label>
                <button className="live-issuer-secondary" disabled={busy}>Save revision</button>
              </form></details>
            </article>)}</div> : <p className="live-issuer-muted">No extraction candidates recorded yet.</p>}
            <button className="live-issuer-secondary" disabled={busy} onClick={() => void loadApproved()}>Load approved observations</button>
            {approved.length ? <>
              <p className="live-issuer-muted">{approved.length} approved observations are available for controlled analytical use. The concept codes below must be mapped explicitly; no statement taxonomy is guessed.</p>
              <form className="live-issuer-grid" onSubmit={calculateApprovedDcf}>
                <label className={fieldClass}>Historical FCFF concept<select name="free_cash_flow_concept_code" required>{approvedConceptCodes.map(code => <option key={code} value={code}>{code}</option>)}</select></label>
                <label className={fieldClass}>Net debt concept<select name="net_debt_concept_code" required>{approvedConceptCodes.map(code => <option key={code} value={code}>{code}</option>)}</select></label>
                <label className={fieldClass}>Diluted shares concept<select name="diluted_shares_concept_code" required>{approvedConceptCodes.map(code => <option key={code} value={code}>{code}</option>)}</select></label>
                <label className={fieldClass}>Monetary unit<input name="monetary_unit" defaultValue="currency" required /></label>
                <label className={fieldClass}>Share unit<input name="share_unit" defaultValue="shares" required /></label>
                <label className={fieldClass}>Valuation date<input name="valuation_date" type="date" defaultValue={workspace.report.period_end} required /></label>
                <label className={fieldClass}>Annual forecast growth rates<input name="forecast_growth_rates" placeholder="0.10, 0.08, 0.05" required /></label>
                <label className={fieldClass}>WACC (decimal)<input name="wacc" type="number" step="any" defaultValue="0.15" required /></label>
                <label className={fieldClass}>Terminal growth (decimal)<input name="terminal_growth_rate" type="number" step="any" defaultValue="0.04" required /></label>
                <button className="live-issuer-primary" disabled={busy}>Calculate FCFF DCF from approved facts</button>
              </form>
              <p className="live-issuer-muted">Rates are decimal fractions: 0.10 means 10%. The selected observations must match the report period, currency and declared units. Unsupported scales or duplicate concept matches are rejected.</p>
              {valuationResult ? <div className="live-issuer-list">
                <article><div><strong>Intrinsic value per share</strong><small>{valuationResult.result.value_per_share} {valuationResult.currency_code}</small></div><span>{valuationResult.methodology_version}</span></article>
                <article><div><strong>Enterprise value</strong><small>{valuationResult.result.enterprise_value} {valuationResult.currency_code}</small></div><span>FCFF DCF</span></article>
                <article><div><strong>Equity value</strong><small>{valuationResult.result.equity_value} {valuationResult.currency_code}</small></div><span>After claims and net debt</span></article>
                <details><summary>Calculation provenance and source lineage</summary>
                  <p className="live-issuer-muted">Input SHA-256: <code>{valuationResult.provenance.input_sha256}</code></p>
                  <p className="live-issuer-muted">Result SHA-256: <code>{valuationResult.provenance.result_sha256}</code></p>
                  <pre className="live-issuer-json">{JSON.stringify(valuationResult.source_observations, null, 2)}</pre>
                  <p className="live-issuer-muted">{valuationResult.publication_note}</p>
                </details>
              </div> : null}
              <pre className="live-issuer-json">{JSON.stringify(approved, null, 2)}</pre>
            </> : null}
          </section>
        </> : <section className="live-issuer-card"><p>Select an existing report or register a new one to begin.</p></section>}
        <p className="live-issuer-muted">All decisions are enforced by the API. The submitter cannot validate or approve their own candidate; a separate validator and reviewer are required.</p>
      </div>
    </main>
  );
}

function Feedback({ error, notice }: { error: string; notice: string }) {
  return <>{error ? <p className="live-issuer-error" role="alert">{error}</p> : null}{notice ? <p className="live-issuer-notice" role="status">{notice}</p> : null}</>;
}

function ConfigNotice() {
  const configured = Boolean(process.env.NEXT_PUBLIC_SUPABASE_URL && process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY && process.env.NEXT_PUBLIC_TEI_API_URL);
  return configured ? null : <p className="live-issuer-error">The web deployment needs NEXT_PUBLIC_SUPABASE_URL, NEXT_PUBLIC_SUPABASE_ANON_KEY and NEXT_PUBLIC_TEI_API_URL before sign-in can work.</p>;
}
