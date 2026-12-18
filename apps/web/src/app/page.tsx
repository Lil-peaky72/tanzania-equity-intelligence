import Link from "next/link";
import {
  ArrowRight,
  ArrowUpRight,
  BarChart3,
  BookOpen,
  Calculator,
  ChartNoAxesCombined,
  Compass,
  FileText,
  GraduationCap,
  Landmark,
  Scale,
  Search,
  ShieldCheck,
  Wallet,
} from "lucide-react";

const learningTools = [
  {
    title: "Academic research lab",
    description: "Build reproducible datasets, run statistical analysis and prepare research outputs.",
    href: "/academic-research",
    icon: GraduationCap,
    label: "STUDY & ANALYSE",
  },
  {
    title: "Company analysis",
    description: "Explore issuer financial statements, reported facts, ratios and peer context.",
    href: "/company-research",
    icon: BookOpen,
    label: "LEARN FROM ISSUERS",
  },
  {
    title: "Financial metrics",
    description: "Understand beta, CAPM, Sharpe, alpha and other performance measures.",
    href: "/financial-metrics",
    icon: Calculator,
    label: "PRACTISE FINANCE",
  },
  {
    title: "Research reports",
    description: "Bring assumptions, methods, calculations and risks into a structured report.",
    href: "/research-report",
    icon: FileText,
    label: "BUILD A REPORT",
  },
];

const marketTools = [
  {
    title: "Market intelligence",
    description: "Explore DSE-listed securities, market activity and available price history.",
    href: "/market-intelligence",
    icon: ChartNoAxesCombined,
    label: "DSE MARKET",
  },
  {
    title: "Equity screener",
    description: "Filter available approved issuer observations by financial concept and value.",
    href: "/equity-screener",
    icon: Search,
    label: "FIND COMPANIES",
  },
  {
    title: "Valuation lab",
    description: "Model company value with DCF, dividend and relative valuation methods.",
    href: "/equity-valuation",
    icon: Scale,
    label: "VALUE AN EQUITY",
  },
  {
    title: "Portfolio & risk",
    description: "Explore diversification, portfolio risk, returns and scenario analysis.",
    href: "/portfolio-risk",
    icon: Wallet,
    label: "UNDERSTAND RISK",
  },
];

function ToolCard({
  title,
  description,
  href,
  icon: Icon,
  label,
}: {
  title: string;
  description: string;
  href: string;
  icon: typeof GraduationCap;
  label: string;
}) {
  const id = `home-tool-${href.replace(/^\//, "")}`;
  return (
    <Link aria-describedby={`${id}-description`} aria-labelledby={`${id}-title`} className="home-tool-card" href={href}>
      <div className="home-tool-top">
        <span aria-hidden="true" className="home-tool-icon"><Icon size={19} strokeWidth={1.8} /></span>
        <span aria-hidden="true" className="home-tool-label">{label}</span>
      </div>
      <h3 id={`${id}-title`}>{title}</h3>
      <p id={`${id}-description`}>{description}</p>
      <span aria-hidden="true" className="home-tool-link">Open workspace <ArrowUpRight size={14} /></span>
    </Link>
  );
}

export default function HomePage() {
  return (
    <main className="tei-home" id="overview">
      <div className="content home-content">
        <section className="home-hero">
          <div className="home-hero-copy">
            <div className="eyebrow"><span className="eyebrow-line" /> TANZANIA CAPITAL MARKETS</div>
            <h1>Understand the market.<br /><em>Build better insight.</em></h1>
            <p className="welcome-copy">
              Tanzania Equity Intelligence brings market information, company analysis and practical financial research into one workspace — for learners, investors and professionals.
            </p>
            <div className="home-hero-actions">
              <Link className="home-primary-action" href="/market-intelligence">Explore the market <ArrowRight size={16} /></Link>
              <Link className="home-secondary-action" href="/academic-research">Explore research tools</Link>
            </div>
          </div>
          <div className="home-hero-aside">
            <div className="home-aside-mark"><Compass size={20} /></div>
            <span className="home-aside-kicker">ONE PLATFORM, MANY USES</span>
            <strong>From your first finance lesson to your next investment decision.</strong>
            <p>Start with the area that matches what you want to do. You can move between workspaces at any time.</p>
            <div className="home-audience-links">
              <a href="#learn-research">I’m here to learn <ArrowUpRight size={13} /></a>
              <a href="#markets-investing">I’m here for markets <ArrowUpRight size={13} /></a>
            </div>
          </div>
        </section>

        <section className="home-trust-strip" aria-label="Platform principles">
          <div><ShieldCheck size={17} /><span><strong>Evidence-led</strong><small>Sources and dates matter</small></span></div>
          <div><BarChart3 size={17} /><span><strong>Transparent methods</strong><small>See assumptions and calculations</small></span></div>
          <div><Landmark size={17} /><span><strong>Tanzania-focused</strong><small>Built around local markets</small></span></div>
        </section>

        <section className="home-audience-section" id="learn-research">
          <div className="home-section-heading">
            <div>
              <span className="home-section-kicker">01 / LEARN & RESEARCH</span>
              <h2>For students, educators and researchers</h2>
              <p>Learn financial concepts, investigate companies and produce work you can explain and reproduce.</p>
            </div>
            <Link href="/academic-research">Go to learning centre <ArrowUpRight size={14} /></Link>
          </div>
          <div className="home-tool-grid">
            {learningTools.map(tool => <ToolCard key={tool.href} {...tool} />)}
          </div>
        </section>

        <section className="home-audience-section" id="markets-investing">
          <div className="home-section-heading">
            <div>
              <span className="home-section-kicker">02 / MARKETS & INVESTING</span>
              <h2>For investors and finance professionals</h2>
              <p>Explore available market information, compare company fundamentals and test investment assumptions.</p>
            </div>
            <Link href="/market-intelligence">Open market centre <ArrowUpRight size={14} /></Link>
          </div>
          <div className="home-tool-grid">
            {marketTools.map(tool => <ToolCard key={tool.href} {...tool} />)}
          </div>
        </section>

        <section className="home-more-tools">
          <div>
            <span className="home-section-kicker">MORE WORKSPACES</span>
            <h2>Go deeper when you’re ready</h2>
            <p>Specialist tools are available for more detailed financial work.</p>
          </div>
          <div className="home-more-links">
            <Link href="/fixed-income">Fixed income <ArrowUpRight size={13} /></Link>
            <Link href="/cost-of-capital">Cost of capital <ArrowUpRight size={13} /></Link>
            <Link href="/equity-liquidity">Equity liquidity <ArrowUpRight size={13} /></Link>
            <Link href="/portfolio-returns">Portfolio returns <ArrowUpRight size={13} /></Link>
            <Link href="/recommendations">Investment recommendations <ArrowUpRight size={13} /></Link>
            <Link href="/issuer-reports">Issuer reports <ArrowUpRight size={13} /></Link>
          </div>
        </section>

        <section className="home-data-note" aria-label="Data availability">
          <div className="home-data-note-icon"><ShieldCheck size={18} /></div>
          <div>
            <strong>Clear data status, not guesswork</strong>
            <p>Some issuer records are research captures awaiting approval, and market-data access is subject to source rights and availability. TEI distinguishes captured information from approved data; a calculation or model output is not a guarantee of investment performance.</p>
          </div>
          <Link href="/market-intelligence">View market workspace <ArrowUpRight size={14} /></Link>
        </section>

        <footer className="page-footer home-footer">
          <span>© 2026 Tanzania Equity Intelligence</span>
          <span><ShieldCheck size={13} /> Evidence-led · Transparent · Tanzania-focused</span>
          <Link href="#overview">Back to top <ArrowUpRight size={13} /></Link>
        </footer>
      </div>
    </main>
  );
}
