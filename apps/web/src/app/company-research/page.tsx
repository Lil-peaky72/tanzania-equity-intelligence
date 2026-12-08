import type { Metadata } from "next";
import { CompanyResearchWorkspace } from "@/features/company-research/company-research-workspace";
import "@/features/company-research/company-research.css";

export const metadata: Metadata = {
  title: "Company research profiles",
  description: "Issuer profiles built from approved, source-linked financial observations.",
};

export default function CompanyResearchPage() {
  return <CompanyResearchWorkspace mode="profile" />;
}
