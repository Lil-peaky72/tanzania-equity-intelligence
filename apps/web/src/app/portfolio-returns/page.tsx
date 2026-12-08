import type { Metadata } from "next";
import { PortfolioReturnsWorkspace } from "@/features/portfolio-returns/portfolio-returns-workspace";

export const metadata: Metadata = {
  title: "Portfolio returns workspace",
  description:
    "Calculate money-weighted portfolio returns using dated investor cash flows and a transparent 365-day XIRR method.",
};

export default function PortfolioReturnsPage() {
  return <PortfolioReturnsWorkspace />;
}
