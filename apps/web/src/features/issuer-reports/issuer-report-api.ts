export interface IssuerReportRecord {
  id: string;
  issuer_code: string;
  title: string;
  period_type: "annual" | "interim" | "quarter";
  period_start: string;
  period_end: string;
  consolidation_scope: "consolidated" | "separate" | "unknown";
  reporting_currency: string;
  registered_by: string;
  registered_at: string;
}
export interface EvidenceRecord {
  id: string; source_name: string; title: string; media_type: string; byte_size: number;
  sha256: string; source_url: string | null; published_at: string | null; retrieved_at: string;
  rights_status: string; rights_notes: string | null;
}
export interface CandidateRecord {
  id: string; concept_code: string; issuer_code: string; period_start: string; period_end: string;
  value: string | number | null; missing_reason: string | null; currency_code: string | null;
  unit: string; scale: string; reported_label: string;
  source: { locator: string; document_title: string; document_sha256: string };
  submitted_by: string; extraction_run_id: string;
}
export interface ReportWorkspace {
  report: IssuerReportRecord; evidence: EvidenceRecord[];
  extraction_runs: Array<{ id: string; evidence_artifact_id: string; status: string; method: string }>;
  candidates: CandidateRecord[]; derived_status: string;
  counts: { evidence: number; extraction_runs: number; candidates: number };
}
export interface ValidationRecord { id: string; revision_id: string | null; result: string; checked_at: string; }

export interface ApprovedObservationRecord {
  candidate_id: string;
  concept_code: string;
  period_start: string;
  period_end: string;
  value: string | number | null;
  currency_code: string | null;
  unit: string;
  scale: string;
  revision_id: string | null;
  validation_report_id: string | null;
  approved_by: string;
  approved_at: string;
  source_name: string;
  source_title: string;
  source_url: string | null;
  source_sha256: string;
  source_locator: string;
  rights_status: string;
}
export interface ApprovedObservationDcfRequest {
  period_start: string;
  period_end: string;
  valuation_date: string;
  currency_code: string;
  monetary_unit: string;
  share_unit: string;
  free_cash_flow_concept_code: string;
  net_debt_concept_code: string;
  diluted_shares_concept_code: string;
  forecast_growth_rates: string[];
  wacc: string;
  terminal_growth_rate: string;
}
export interface ApprovedObservationDcfResponse {
  valuation_run_id: string;
  calculation: string;
  methodology_version: string;
  valuation_date: string;
  currency_code: string;
  result: {
    enterprise_value: string;
    equity_value: string;
    value_per_share: string;
    terminal_value: string;
    present_value_of_forecast_cash_flows: string;
    terminal_value_present_value: string;
    [key: string]: unknown;
  };
  provenance: {
    input_snapshot: string;
    result_snapshot: string;
    input_sha256: string;
    result_sha256: string;
  };
  source_observations: ApprovedObservationRecord[];
  publication_note: string;
}
export interface AuthSession {
  access_token: string; expires_in: number; token_type: string; user: { id: string; email?: string };
}

function requiredEnv(name: string, value: string | undefined): string {
  if (!value) throw new Error(`Missing public configuration: ${name}`);
  return value.replace(/\/$/, "");
}
function config() {
  return {
    supabaseUrl: requiredEnv("NEXT_PUBLIC_SUPABASE_URL", process.env.NEXT_PUBLIC_SUPABASE_URL),
    anonKey: requiredEnv("NEXT_PUBLIC_SUPABASE_ANON_KEY", process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY),
    apiUrl: requiredEnv("NEXT_PUBLIC_TEI_API_URL", process.env.NEXT_PUBLIC_TEI_API_URL),
  };
}
async function readError(response: Response): Promise<string> {
  try {
    const payload = await response.json();
    const detail = payload?.detail;
    if (typeof detail === "string") return detail;
    if (detail?.message) return detail.message;
    return JSON.stringify(detail ?? payload);
  } catch { return `Request failed with HTTP ${response.status}`; }
}
export async function signInWithPassword(email: string, password: string): Promise<AuthSession> {
  const settings = config();
  const response = await fetch(`${settings.supabaseUrl}/auth/v1/token?grant_type=password`, {
    method: "POST", headers: { apikey: settings.anonKey, "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
  if (!response.ok) throw new Error(await readError(response));
  return response.json() as Promise<AuthSession>;
}
async function apiRequest<T>(path: string, token: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  headers.set("Authorization", `Bearer ${token}`);
  headers.set("Content-Type", "application/json");
  const response = await fetch(`${config().apiUrl}/api/v1/issuer-reports${path}`, {
    ...init, headers, cache: "no-store",
  });
  if (!response.ok) throw new Error(await readError(response));
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}
function toBase64(bytes: Uint8Array): string {
  let binary = "";
  const chunkSize = 0x8000;
  for (let offset = 0; offset < bytes.length; offset += chunkSize) {
    binary += String.fromCharCode(...bytes.subarray(offset, offset + chunkSize));
  }
  return btoa(binary);
}
export const issuerReportApi = {
  listReports: (token: string) => apiRequest<IssuerReportRecord[]>("", token),
  createReport: (token: string, payload: {
    issuer_code: string; title: string; period_type: "annual" | "interim" | "quarter";
    period_start: string; period_end: string; consolidation_scope: "consolidated" | "separate" | "unknown";
    reporting_currency: string;
  }) => apiRequest<IssuerReportRecord>("", token, { method: "POST", body: JSON.stringify(payload) }),
  getWorkspace: (token: string, reportId: string) =>
    apiRequest<ReportWorkspace>(`/${encodeURIComponent(reportId)}`, token),
  uploadEvidence: async (token: string, reportId: string, file: File, metadata: {
    source_name: string; title: string; retrieved_at: string; published_at?: string; source_url?: string;
  }) => {
    const bytes = new Uint8Array(await file.arrayBuffer());
    const mediaType = file.type === "application/pdf" || file.type === "text/csv"
      ? file.type : file.name.toLowerCase().endsWith(".csv") ? "text/csv" : "application/pdf";
    return apiRequest<EvidenceRecord>(`/${encodeURIComponent(reportId)}/evidence/upload`, token, {
      method: "POST", body: JSON.stringify({ ...metadata, media_type: mediaType, content_base64: toBase64(bytes) }),
    });
  },
  recordExtractionRun: (token: string, reportId: string, payload: {
    evidence_artifact_id: string; method: "manual" | "pdf_text" | "ocr" | "html_parser" | "api" | "csv_import"; extractor_name: string; extractor_version: string;
    status: "completed"; started_at: string; completed_at: string;
  }) => apiRequest<{ id: string }>(`/${encodeURIComponent(reportId)}/extraction-runs`, token, {
    method: "POST", body: JSON.stringify(payload),
  }),
  recordCandidates: (token: string, runId: string, candidates: Array<{
    concept_code: string; period_start: string; period_end: string; value: string | null;
    missing_reason?: string; currency_code?: string; unit: string; scale: string;
    reported_label: string; locator: string;
  }>) => apiRequest<CandidateRecord[]>(`/extraction-runs/${encodeURIComponent(runId)}/candidates`, token, {
    method: "POST", body: JSON.stringify({ candidates }),
  }),
  listRevisions: (token: string, candidateId: string) =>
    apiRequest<Array<{ id: string; revision_number: number }>>(`/candidates/${encodeURIComponent(candidateId)}/revisions`, token),
  listValidations: (token: string, candidateId: string) =>
    apiRequest<ValidationRecord[]>(`/candidates/${encodeURIComponent(candidateId)}/validations`, token),
  reviseCandidate: (token: string, candidateId: string, payload: {
    value: string | null; missing_reason?: string; reported_label: string; locator: string; reason: string;
  }) => apiRequest<{ id: string }>(`/candidates/${encodeURIComponent(candidateId)}/revisions`, token, {
    method: "POST", body: JSON.stringify(payload),
  }),
  validateCandidate: (token: string, candidateId: string, revisionId?: string) =>
    apiRequest<{ id: string; result: string }>(
      `/candidates/${encodeURIComponent(candidateId)}/validations${revisionId ? `?revision_id=${encodeURIComponent(revisionId)}` : ""}`,
      token, { method: "POST" },
    ),
  reviewCandidate: (token: string, candidateId: string, validationReportId: string, decision: "approved" | "rejected", reason?: string) =>
    apiRequest<{ id: string; decision: string }>(`/candidates/${encodeURIComponent(candidateId)}/review-decisions`, token, {
      method: "POST", body: JSON.stringify({ validation_report_id: validationReportId, decision, reason }),
    }),
  approvedObservations: (token: string, reportId: string) =>
    apiRequest<ApprovedObservationRecord[]>(`/${encodeURIComponent(reportId)}/approved-observations`, token),
  calculateApprovedDcf: (token: string, reportId: string, payload: ApprovedObservationDcfRequest) =>
    apiRequest<ApprovedObservationDcfResponse>(`/${encodeURIComponent(reportId)}/valuations/dcf`, token, {
      method: "POST", body: JSON.stringify(payload),
    }),
};
