import type { Metadata } from "next";
import { IssuerReportWorkspace } from "@/features/issuer-reports/components/issuer-report-workspace";

export const metadata: Metadata = {
  title: "Issuer reports",
  description:
    "Review source documents, extracted financial statement candidates and provenance in the TEI demonstration workspace.",
};

export default function IssuerReportsPage() {
  return <IssuerReportWorkspace />;
}
