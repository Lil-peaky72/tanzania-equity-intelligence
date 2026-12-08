import type { Metadata } from "next";
import { PortfolioStudioWorkspace } from "@/features/portfolio-studio/portfolio-studio-workspace";
import "@/features/portfolio-studio/portfolio-studio.css";

export const metadata: Metadata = {
  title: "Portfolio Management Studio",
  description: "Track portfolio transactions, dividends, manual valuations and portfolio comparisons.",
};

export default function PortfolioStudioPage() {
  return <PortfolioStudioWorkspace />;
}
