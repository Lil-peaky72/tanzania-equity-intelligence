"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useMemo, useState, type ReactNode } from "react";
import {
  Activity,
  BarChart3,
  BookOpenText,
  Building2,
  Calculator,
  ChartNoAxesCombined,
  FileText,
  FlaskConical,
  Landmark,
  Menu,
  Search,
  ShieldCheck,
  Wallet,
  X,
} from "lucide-react";
import "./tei-app-shell.css";

const navigation = [
  { label: "Overview", href: "/", icon: Activity },
  { label: "Market intelligence", href: "/market-intelligence", icon: ChartNoAxesCombined },
  { label: "Company intelligence", href: "/issuer-reports", icon: Building2 },
  { label: "Company research", href: "/company-research", icon: Building2 },
  { label: "Equity screener", href: "/equity-screener", icon: Search },
  { label: "Recommendation Center", href: "/recommendations", icon: ChartNoAxesCombined },
  { label: "Equity valuation", href: "/equity-valuation", icon: Calculator },
  { label: "Research report", href: "/research-report", icon: FileText },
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

export function TeiAppShell({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [query, setQuery] = useState("");
  const [user, setUser] = useState<{ id: string; email: string | null; displayName: string | null } | null>(null);
  const [accountError, setAccountError] = useState("");

  useEffect(() => {
    let active = true;
    const loadSession = () => {
      fetch("/api/research-auth/session", { cache: "no-store" })
        .then(async response => {
          if (!active) return;
          if (!response.ok) {
            setUser(null);
            return;
          }
          const payload = await response.json() as { user?: typeof user };
          if (active) setUser(payload.user ?? null);
        })
        .catch(() => { if (active) setUser(null); });
    };
    const onAuthChange = (event: Event) => {
      const detail = (event as CustomEvent<typeof user>).detail;
      setUser(detail ?? null);
    };
    loadSession();
    window.addEventListener("tei-auth-change", onAuthChange);
    return () => {
      active = false;
      window.removeEventListener("tei-auth-change", onAuthChange);
    };
  }, []);

  async function signOut() {
    setAccountError("");
    try {
      const response = await fetch("/api/research-auth/logout", { method: "POST" });
      if (!response.ok) throw new Error("Could not sign out. Try again.");
      setUser(null);
      window.dispatchEvent(new CustomEvent("tei-auth-change", { detail: null }));
      router.push("/");
    } catch (cause) {
      setAccountError(cause instanceof Error ? cause.message : "Could not sign out.");
    }
  }

  const matches = useMemo(() => {
    const normalized = query.trim().toLowerCase();
    if (!normalized) return navigation;
    return navigation.filter(item =>
      item.label.toLowerCase().includes(normalized),
    );
  }, [query]);

  const current = navigation.find(item =>
    item.href === "/" ? pathname === "/" : pathname.startsWith(item.href),
  );

  return (
    <div className="tei-app-shell">
      {mobileOpen ? (
        <button
          className="tei-nav-backdrop"
          aria-label="Close navigation"
          onClick={() => setMobileOpen(false)}
        />
      ) : null}

      <aside className={mobileOpen ? "tei-sidebar tei-sidebar-open" : "tei-sidebar"}>
        <Link className="tei-brand" href="/" aria-label="TEI home" onClick={() => setMobileOpen(false)}>
          <span className="tei-brand-mark" aria-hidden="true"><i /><i /><i /></span>
          <span><strong>TEI</strong><small>TANZANIA EQUITY INTELLIGENCE</small></span>
        </Link>

        <div className="tei-workspace">
          <span className="tei-workspace-icon"><Landmark size={17} /></span>
          <span><strong>Research workspace</strong><small>Academic edition</small></span>
        </div>

        <span className="tei-nav-label">WORKSPACE</span>
        <nav className="tei-nav" aria-label="Main navigation">
          {navigation.map(item => {
            const Icon = item.icon;
            const active = item.href === "/"
              ? pathname === "/"
              : pathname.startsWith(item.href);
            return (
              <Link
                key={item.href}
                href={item.href}
                className={active ? "tei-nav-item tei-nav-active" : "tei-nav-item"}
                aria-current={active ? "page" : undefined}
                onClick={() => setMobileOpen(false)}
              >
                <Icon size={17} strokeWidth={1.8} />
                <span>{item.label}</span>
                {active ? <i aria-hidden="true" /> : null}
              </Link>
            );
          })}
        </nav>

        <div className="tei-sidebar-footer">
          <div><ShieldCheck size={17} /><span><strong>Evidence first</strong><small>Traceable research data</small></span></div>
          <footer><span>TEI FOUNDATION</span><span>v0.1.0 · DEVELOPMENT</span></footer>
        </div>
      </aside>

      <section className="tei-main">
        <header className="tei-topbar">
          <button
            className="tei-mobile-toggle"
            aria-label={mobileOpen ? "Close navigation" : "Open navigation"}
            aria-expanded={mobileOpen}
            onClick={() => setMobileOpen(value => !value)}
          >
            {mobileOpen ? <X size={19} /> : <Menu size={19} />}
          </button>
          <div className="tei-breadcrumb">
            <span>Workspace</span><b>/</b><strong>{current?.label ?? "Workspace"}</strong>
          </div>
          <div className="tei-topbar-actions">
            <span className="tei-environment"><i /> DEVELOPMENT</span>
            <details className="tei-search-disclosure">
              <summary className="tei-search-toggle" aria-label="Search workspaces">
                <Search size={18} />
              </summary>
              <div className="tei-search-panel" role="search">
                <label htmlFor="tei-workspace-search">Find a workspace</label>
                <input
                  id="tei-workspace-search"
                  value={query}
                  onChange={event => setQuery(event.target.value)}
                  placeholder="Search modules"
                />
                <div className="tei-search-results">
                  {matches.length ? matches.map(item => (
                    <Link key={item.href} href={item.href}>
                      {item.label}
                    </Link>
                  )) : <span>No matching workspace.</span>}
                </div>
              </div>
            </details>
            {user ? (
              <details className="tei-account-disclosure">
                <summary className="tei-avatar" aria-label="Open account menu">
                  {(user.displayName?.[0] ?? user.email?.[0] ?? "U").toUpperCase()}
                </summary>
                <div className="tei-account-menu">
                  <strong>{user.displayName || user.email || "Signed in"}</strong>
                  <Link href="/account">Account profile</Link>
                  <Link href="/academic-research">Saved research</Link>
                  <button type="button" onClick={signOut}>Sign out</button>
                  {accountError ? <span role="alert">{accountError}</span> : null}
                </div>
              </details>
            ) : (
              <Link className="tei-avatar" href="/login" aria-label="Sign in to TEI">G</Link>
            )}
          </div>
        </header>

        <div className="tei-content">{children}</div>
      </section>
    </div>
  );
}
