import type { Metadata } from "next";
import { AcademicResearchWorkspace } from "@/features/academic-research/academic-research-workspace";

export const metadata: Metadata = {
  title: "Academic research lab",
  description:
    "Run reproducible descriptive statistics, Pearson correlation and simple OLS regression for Tanzanian financial research.",
};

export default function AcademicResearchPage() {
  return <AcademicResearchWorkspace />;
}
