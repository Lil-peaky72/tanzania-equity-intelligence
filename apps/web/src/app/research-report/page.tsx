import type { Metadata } from "next";
import { ResearchReportWorkspace } from "@/features/research-report/research-report-workspace";
import "@/features/research-report/research-report.css";

export const metadata: Metadata = {
  title: "Equity Research Report Generator",
  description: "Create evidence-led issuer research reports with valuation provenance and publication controls.",
};

export default function ResearchReportPage() {
  return <ResearchReportWorkspace />;
}
