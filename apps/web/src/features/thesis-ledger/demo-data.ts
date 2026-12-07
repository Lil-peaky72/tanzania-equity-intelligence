import type { InvestmentThesis } from "./types";

export const DEMO_THESES: InvestmentThesis[] = [
  {
    id: "thesis-demo-tbl",
    companyId: "TBL",
    instrument: "DSE:TBL",
    currency: "TZS",
    title: "Synthetic TBL operating resilience thesis",
    bullCase:
      "A hypothetical improvement in pricing discipline and distribution productivity could support resilient operating performance.",
    bearCase:
      "Input-cost pressure and changing consumer demand could constrain margins and weaken the investment case.",
    rationale:
      "This is a synthetic, pre-registration framework demonstrating how a DSE-listed issuer thesis can be documented before outcome evidence exists.",
    horizon: "Next financial year",
    assumptions: [
      "Synthetic assumption: reported operating margins are available for the stated observation period.",
      "Synthetic assumption: the analyst distinguishes publication dates from observation periods.",
    ],
    risksAndCatalysts: [
      "Commodity and packaging input-cost changes",
      "Distribution and working-capital efficiency",
      "Changes in excise or consumer-tax policy",
    ],
    status: "Active",
    author: "Demo analyst",
    createdAt: "2026-11-01T09:00:00+03:00",
    updatedAt: "2026-12-01T10:30:00+03:00",
    synthetic: true,
    evidence: [
      {
        id: "evidence-demo-1",
        description: "Synthetic neutral evidence placeholder for publication-date and observation-date separation.",
        sourceName: "Synthetic issuer-document example",
        sourceUrl: "",
        sourceReference: "Synthetic document: annual report example, page 1",
        publicationDate: "2026-01-15",
        retrievedAt: "2026-01-20T09:00:00+03:00",
        observationDate: "2025-12-31",
        classification: "Neutral",
        reliability: "Unverified",
        metricReference: "No live metric supplied",
        commentary: "This record intentionally contains no claim about a real company figure.",
        addedBy: "Demo analyst",
        addedAt: "2026-11-05T09:00:00+03:00",
        synthetic: true,
      },
    ],
    predictions: [
      {
        id: "prediction-demo-1",
        statement: "A synthetic gross-margin threshold will improve by a defined amount.",
        metric: "Gross margin",
        unit: "percentage points",
        currency: "TZS",
        baselineValue: "Not supplied",
        targetValue: "At least +2 percentage points",
        direction: "Increases",
        evaluationDate: "2026-12-31",
        evidenceIds: ["evidence-demo-1"],
        author: "Demo analyst",
        registeredAt: "2026-11-06T08:30:00+03:00",
        outcome: "Pending",
        outcomeValue: "",
        outcomeEvaluatedAt: "",
        outcomeCommentary: "",
        synthetic: true,
        revisions: [],
      },
    ],
    decisions: [
      {
        id: "decision-demo-1",
        decision: "Maintain thesis",
        decidedAt: "2026-12-01T10:30:00+03:00",
        explanation: "The synthetic evidence set does not yet support a change; no real market outcome is inferred.",
        evidenceIds: ["evidence-demo-1"],
        actor: "Demo analyst",
        synthetic: true,
      },
    ],
    revisions: [
      {
        id: "revision-demo-1",
        revisionNumber: 1,
        changedAt: "2026-12-01T10:30:00+03:00",
        author: "Demo analyst",
        summary: "Clarified the monitoring assumptions. Synthetic record only.",
      },
    ],
  },
];
