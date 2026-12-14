"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";
import {
  Activity,
  ArrowUpRight,
  BarChart3,
  Building2,
  Calculator,
  ChartNoAxesCombined,
  Database,
  FileCheck2,
  FileText,
  FlaskConical,
  Landmark,
  Layers3,
  LockKeyhole,
  Menu,
  Search,
  X,
  ShieldCheck,
  Wallet,
  BookOpenText,
} from "lucide-react";

const navigation = [
  { label: "Overview", href: "#overview", icon: Activity, active: true },
  { label: "Market intelligence", href: "/market-intelligence", icon: ChartNoAxesCombined },
  { label: "Company intelligence", href: "/issuer-reports", icon: Building2 },
  { label: "Company research", href: "/company-research", icon: Building2 },
  { label: "Equity screener", href: "/equity-screener", icon: Search },
  { label: "Equity valuation", href: "/equity-valuation", icon: Calculator },
  { label: "Research report generator", href: "/research-report", icon: FileText },
  { label: "Cost of capital", href: "/cost-of-capital", icon: Calculator },
  { label: "Equity liquidity", href: "/equity-liquidity", icon: BarChart3 },
  { label: "Fixed income", href: "/fixed-income", icon: Landmark },
  { label: "Portfolio studio", href: "/portfolio-studio", icon: Wallet },
  { label: "Portfolio & risk", href: "/portfolio-risk", icon: Wallet },
  { label: "Money-weighted returns", href: "/portfolio-returns", icon: Activity },
  { label: "Financial metrics", href: "/financial-metrics", icon: Calculator },
  { label: "Academic research", href: "/academic-research", icon: FlaskConical },
  { label: "Investment thesis ledger", href: "/thesis-ledger", icon: BookOpenText },
];

const modules = [
  {
    title: "Market intelligence",
    description: "Explore DSE securities, market activity, indices and verified price history.",
    icon: ChartNoAxesCombined,
    href: "/market-intelligence",
    tag: "DSE",
  },
  {
    title: "Company intelligence",
    description: "Trace issuer financial statements, ratios, corporate actions and peer data.",
    icon: Building2,
    href: "/issuer-reports",
    tag: "ISSUERS",
  },
  {
    title: "Equity valuation lab",
    description: "Build DCF, DDM, CAPM and WACC models with transparent assumptions.",
    icon: Calculator,
    href: "/equity-valuation",
    tag: "VALUATION",
  },
  {
    title: "Cost of capital laboratory",
    description: "Build CAPM cost of equity, after-tax debt cost, WACC and levered or unlevered beta assumptions.",
    icon: Calculator,
    href: "/cost-of-capital",
    tag: "WACC",
  },
  {
    title: "Equity liquidity diagnostics",
    description: "Measure observed-session liquidity, zero-trading frequency, Amihud illiquidity and turnover.",
    icon: BarChart3,
    href: "/equity-liquidity",
    tag: "LIQUIDITY",
  },
  {
    title: "Fixed income lab",
    description: "Analyse bond cash flows, yields, duration, convexity and DV01.",
    icon: Landmark,
    href: "/fixed-income",
    tag: "BONDS",
  },
  {
    title: "Portfolio & risk lab",
    description: "Study returns, covariance, diversification, beta and portfolio risk.",
    icon: Wallet,
    href: "/portfolio-risk",
    tag: "RISK",
  },
  {
    title: "Portfolio returns lab",
    description: "Calculate investor-perspective money-weighted returns from dated contributions and distributions.",
    icon: Activity,
    href: "/portfolio-returns",
    tag: "XIRR",
  },
  {
    title: "Financial metrics calculator",
    description: "Calculate beta, Jensen alpha, CAPM, Sharpe, Treynor, Sortino and benchmark-relative performance.",
    icon: Calculator,
    href: "/financial-metrics",
    tag: "METRICS",
  },
  {
    title: "Academic research lab",
    description: "Prepare reproducible datasets, statistical analysis and research outputs.",
    icon: FlaskConical,
    href: "/academic-research",
    tag: "RESEARCH",
  },
  {
    title: "Investment thesis & prediction ledger",
    description: "Track evidence-backed investment theses, forecasts and later outcomes. The current workspace is a local synthetic-data demo.",
    icon: BookOpenText,
    href: "/thesis-ledger",
    tag: "LEDGER",
  },
];

function BrandMark() {
  return (
    <div className="brand-mark" aria-hidden="true">
      <span />
      <span />
      <span />
    </div>
  );
}

export default function HomePage() {
  const pathname = usePathname();
  const [mobileNavOpen, setMobileNavOpen] = useState(false);

  return (
    <main className="app-shell" id="overview">
      {mobileNavOpen ? <button className="mobile-nav-backdrop" aria-label="Close navigation" onClick={() => setMobileNavOpen(false)} /> : null}
      <aside className={mobileNavOpen ? "sidebar mobile-open" : "sidebar"}>
        <Link className="brand" href="#overview" aria-label="TEI home">
          <BrandMark />
          <span className="brand-copy">
            <strong>TEI</strong>
            <small>TANZANIA EQUITY INTELLIGENCE</small>
          </span>
        </Link>

        <div className="workspace-switcher">
          <div className="workspace-icon"><Landmark size={17} /></div>
          <div>
            <strong>Research workspace</strong>
            <span>Academic edition</span>
          </div>
          <Layers3 size={15} className="muted-icon" />
        </div>

        <div className="nav-label">WORKSPACE</div>
        <nav className="main-nav" aria-label="Main navigation">
          {navigation.map((item) => {
            const Icon = item.icon;
            return (
              <Link
                key={item.label}
                href={item.href}
                className={(item.href.startsWith("/") ? pathname === item.href : pathname === "/" && item.href === "#overview") ? "nav-item active" : "nav-item"}
                aria-current={(item.href.startsWith("/") ? pathname === item.href : pathname === "/" && item.href === "#overview") ? "page" : undefined}
                onClick={() => setMobileNavOpen(false)}
              >
                <Icon size={17} strokeWidth={1.8} />
                <span>{item.label}</span>
                {item.active ? <span className="active-dot" /> : null}
              </Link>
            );
          })}
        </nav>

        <div className="sidebar-bottom">
          <div className="integrity-mini">
            <div className="integrity-icon"><ShieldCheck size={17} /></div>
            <div>
              <strong>Evidence first</strong>
              <span>Traceable research data</span>
            </div>
          </div>
          <div className="sidebar-foot">
            <span>TEI FOUNDATION</span>
            <span>v0.1.0 · DEVELOPMENT</span>
          </div>
        </div>
      </aside>

      <section className="main-area">
        <header className="topbar">
          <button className="mobile-nav-toggle" aria-label={mobileNavOpen ? "Close navigation" : "Open navigation"} aria-expanded={mobileNavOpen} onClick={() => setMobileNavOpen(!mobileNavOpen)}>{mobileNavOpen ? <X size={19} /> : <Menu size={19} />}</button>
          <div className="breadcrumb">
            <span>Workspace</span>
            <span className="crumb-separator">/</span>
            <strong>Overview</strong>
          </div>
          <div className="topbar-actions">
            <div className="environment-pill"><span /> DEVELOPMENT</div>
            <span className="icon-button" aria-label="Search is planned" title="Search is planned">
              <Search size={18} />
            </span>
            <div className="avatar" aria-label="Guest workspace">G</div>
          </div>
        </header>

        <div className="content">
          <section className="welcome-row">
            <div>
              <div className="eyebrow"><span className="eyebrow-line" /> TANZANIA CAPITAL MARKETS</div>
              <h1>Research with <em>evidence.</em></h1>
              <p className="welcome-copy">
                A connected workspace for market intelligence, financial modelling and reproducible academic research.
              </p>
            </div>
            <div className="date-card">
              <span>PLATFORM STATUS</span>
              <strong><i /> Foundation build</strong>
              <small>Market data remains rights-gated</small>
            </div>
          </section>

          <section className="integrity-banner" aria-label="Data integrity notice">
            <div className="banner-icon"><LockKeyhole size={18} /></div>
            <div className="banner-copy">
              <strong>Evidence-first mode is active</strong>
              <span>No market prices or company figures are displayed until their sources, dates and verification status are established.</span>
            </div>
            <div className="banner-status"><ShieldCheck size={15} /> DATA INTEGRITY</div>
          </section>

          <section className="metrics-grid" aria-label="Platform data status">
            <article className="metric-card">
              <div className="metric-top"><span>VERIFIED SECURITIES</span><Building2 size={17} /></div>
              <div className="metric-value">—</div>
              <div className="metric-foot"><span className="neutral-dot" /> Awaiting reference data</div>
            </article>
            <article className="metric-card">
              <div className="metric-top"><span>MARKET OBSERVATIONS</span><BarChart3 size={17} /></div>
              <div className="metric-value">—</div>
              <div className="metric-foot"><span className="neutral-dot" /> No verified feed connected</div>
            </article>
            <article className="metric-card">
              <div className="metric-top"><span>ISSUER DOCUMENTS</span><FileText size={17} /></div>
              <div className="metric-value">—</div>
              <div className="metric-foot"><span className="neutral-dot" /> Source registry pending</div>
            </article>
            <article className="metric-card">
              <div className="metric-top"><span>RESEARCH DATASETS</span><Database size={17} /></div>
              <div className="metric-value">—</div>
              <div className="metric-foot"><span className="neutral-dot" /> No datasets published</div>
            </article>
          </section>

          <section className="section-heading">
            <div>
              <div className="eyebrow">RESEARCH TOOLKIT</div>
              <h2>Explore the laboratories</h2>
              <p>Purpose-built tools for Tanzanian financial research.</p>
            </div>
            <span className="section-count">10 MODULES</span>
          </section>

          <section className="module-grid">
            {modules.map((module) => {
              const Icon = module.icon;
              return (
                <article className="module-card" id={module.href.slice(1)} key={module.title}>
                  <div className="module-card-top">
                    <div className="module-icon"><Icon size={19} strokeWidth={1.8} /></div>
                    <span className="module-tag">{module.tag}</span>
                  </div>
                  <h3>{module.title}</h3>
                  <p>{module.description}</p>
                  {module.href === "/market-intelligence" ? (
                    <Link className="module-link" href={module.href}>Open market intelligence</Link>
                  ) : module.href === "/issuer-reports" ? (
                    <Link className="module-link" href={module.href}>Open report workspace</Link>
                  ) : module.href === "/company-research" ? (
                    <Link className="module-link" href={module.href}>Open company research</Link>
                  ) : module.href === "/equity-screener" ? (
                    <Link className="module-link" href={module.href}>Open equity screener</Link>
                  ) : module.href === "/equity-valuation" ? (
                    <Link className="module-link" href={module.href}>Open valuation lab</Link>
                  ) : module.href === "/research-report" ? (
                    <Link className="module-link" href={module.href}>Open research report generator</Link>
                  ) : module.href === "/cost-of-capital" ? (
                    <Link className="module-link" href={module.href}>Open cost of capital lab</Link>
                  ) : module.href === "/equity-liquidity" ? (
                    <Link className="module-link" href={module.href}>Open liquidity diagnostics</Link>
                  ) : module.href === "/fixed-income" ? (
                    <Link className="module-link" href={module.href}>Open fixed income lab</Link>
                  ) : module.href === "/portfolio-studio" ? (
                    <Link className="module-link" href={module.href}>Open portfolio studio</Link>
                  ) : module.href === "/portfolio-risk" ? (
                    <Link className="module-link" href={module.href}>Open portfolio risk lab</Link>
                  ) : module.href === "/portfolio-returns" ? (
                    <Link className="module-link" href={module.href}>Open money-weighted returns</Link>
                  ) : module.href === "/financial-metrics" ? (
                    <Link className="module-link" href={module.href}>Open financial metrics calculator</Link>
                  ) : module.href === "/academic-research" ? (
                    <Link className="module-link" href={module.href}>Open academic research lab</Link>
                  ) : module.href === "/thesis-ledger" ? (
                    <Link className="module-link" href={module.href}>Open thesis ledger</Link>
                  ) : (
                    <div className="module-link">Workspace planned</div>
                  )}
                </article>
              );
            })}
          </section>

          <section className="lower-grid">
            <article className="activity-card">
              <div className="card-heading">
                <div>
                  <span className="eyebrow">DATA GOVERNANCE</span>
                  <h2>Research data lifecycle</h2>
                </div>
                <FileCheck2 size={19} />
              </div>
              <div className="lifecycle">
                {[
                  ["01", "Source evidence", "Original reports and market publications"],
                  ["02", "Raw capture", "Preserved values and document provenance"],
                  ["03", "Validation", "Automated checks and anomaly detection"],
                  ["04", "Human review", "Review, corrections and approval history"],
                  ["05", "Analytics", "Approved facts feed reproducible models"],
                ].map(([number, title, description], index) => (
                  <div className="lifecycle-step" key={number}>
                    <div className={index === 0 ? "step-number current" : "step-number"}>{number}</div>
                    <div className="step-copy"><strong>{title}</strong><span>{description}</span></div>
                    {index === 0 ? <span className="step-state">DESIGNED</span> : <span className="step-state pending">PLANNED</span>}
                  </div>
                ))}
              </div>
            </article>

            <article className="sources-card">
              <div className="card-heading">
                <div>
                  <span className="eyebrow">SOURCE FRAMEWORK</span>
                  <h2>Primary source priorities</h2>
                </div>
                <Database size={19} />
              </div>
              <div className="source-list">
                <div className="source-row"><div className="source-symbol">DSE</div><div><strong>Dar es Salaam Stock Exchange</strong><span>Listed securities and market publications</span></div><span className="source-state">TO ASSESS</span></div>
                <div className="source-row"><div className="source-symbol">BoT</div><div><strong>Bank of Tanzania</strong><span>Government securities, rates and FX</span></div><span className="source-state">TO ASSESS</span></div>
                <div className="source-row"><div className="source-symbol">NBS</div><div><strong>National Bureau of Statistics</strong><span>Inflation and macroeconomic series</span></div><span className="source-state">TO ASSESS</span></div>
                <div className="source-row"><div className="source-symbol">IR</div><div><strong>Issuer reports</strong><span>Annual and interim financial statements</span></div><span className="source-state">TO ASSESS</span></div>
              </div>
              <div className="source-note"><LockKeyhole size={14} /> Access and redistribution rights must be reviewed before ingestion.</div>
            </article>
          </section>

          <footer className="page-footer">
            <span>© 2026 Tanzania Equity Intelligence</span>
            <span><ShieldCheck size={13} /> Transparent methods · Traceable data · Tested calculations</span>
            <Link href="#overview">Back to top <ArrowUpRight size={13} /></Link>
          </footer>
        </div>
      </section>
    </main>
  );
}
