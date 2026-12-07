export type HealthStatus = "ok" | "degraded";

export interface ApiHealthResponse {
  status: HealthStatus;
  service: string;
  version: string;
  timestamp: string;
}

export interface DataReadiness {
  sourceRegistryConfigured: boolean;
  verifiedSecurities: number | null;
  approvedObservations: number | null;
  latestSuccessfulImportAt: string | null;
}
