import type { Metadata } from "next";
import type { ReactNode } from "react";
import "./globals.css";
import "../features/issuer-reports/issuer-reports.css";
import "../features/portfolio-risk/portfolio-risk.css";
import "../features/thesis-ledger/thesis-ledger.css";
import "../features/market-intelligence/market-intelligence.css";

export const metadata: Metadata = {
  title: {
    default: "Tanzania Equity Intelligence",
    template: "%s | TEI",
  },
  description:
    "An evidence-first academic financial intelligence platform for Tanzania's capital markets.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: ReactNode;
}>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
