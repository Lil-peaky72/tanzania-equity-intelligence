import type { Metadata } from "next";
import { RecommendationCenter } from "@/features/recommendations/recommendation-center";
import "@/features/recommendations/recommendation-center.css";

export const metadata: Metadata = {
  title: "Buy/Hold/Sell Recommendation Center",
  description:
    "Calculate transparent, evidence-linked equity recommendations from dated TEI calculation outputs.",
};

export default function RecommendationsPage() {
  return <RecommendationCenter />;
}
