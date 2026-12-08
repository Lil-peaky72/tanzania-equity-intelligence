import type { Metadata } from "next";
import { LiveIssuerReportWorkspace } from "@/features/issuer-reports/components/live-issuer-report-workspace";
import "@/features/issuer-reports/live-issuer-reports.css";

export const metadata: Metadata = {
  title: "Issuer reports",
  description:
    "Authenticated issuer report intake, evidence preservation, extraction, validation and independent review.",
};

export default function IssuerReportsPage() {
  return <LiveIssuerReportWorkspace />;
}
