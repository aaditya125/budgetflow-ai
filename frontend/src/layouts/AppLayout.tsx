import React, { useState } from "react";
import { NavLink, Outlet, useLocation } from "react-router-dom";
import {
  BarChart3,
  BookOpen,
  Cpu,
  History,
  LayoutDashboard,
  Menu,
  Play,
  Settings,
  ShieldAlert,
  Wallet,
  X,
} from "lucide-react";
import { BrandLogo } from "../components/BrandLogo";
import { useAppContext } from "../context/AppContext";

const NAV_ITEMS = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard, end: true },
  { to: "/playground", label: "Playground", icon: Play },
  { to: "/analytics", label: "Analytics", icon: BarChart3 },
  { to: "/requests", label: "Request History", icon: History },
  { to: "/budgets", label: "Budgets", icon: Wallet },
  { to: "/providers", label: "Models & Providers", icon: Cpu },
  { to: "/settings", label: "Settings", icon: Settings },
  { to: "/docs", label: "Documentation", icon: BookOpen },
];

export const AppLayout: React.FC = () => {
  const { mode, currency, backendOnline, settings, setMode, setCurrency } = useAppContext();
  const [mobileOpen, setMobileOpen] = useState(false);
  const location = useLocation();

  const sidebarContent = (
    <div className="flex h-full flex-col bg-bf-sidebar/90 backdrop-blur-xl">
      <div className="flex items-center justify-between border-b border-white/[0.07] px-4 py-4">
        <NavLink to="/" onClick={() => setMobileOpen(false)}>
          <BrandLogo />
        </NavLink>
        <button
          type="button"
          onClick={() => setMobileOpen(false)}
          className="rounded-lg p-1.5 text-bf-muted hover:bg-bf-card lg:hidden"
          aria-label="Close navigation"
        >
          <X className="h-5 w-5" />
        </button>
      </div>

      <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-4" aria-label="Primary navigation">
        {NAV_ITEMS.map(({ to, label, icon: Icon, end }) => (
          <NavLink
            key={to}
            to={to}
            end={end}
            onClick={() => setMobileOpen(false)}
            className={({ isActive }) =>
              `group relative flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition-all duration-200 ${
                isActive
                  ? "bg-gradient-to-r from-bf-accent/18 via-bf-cyan/10 to-transparent text-bf-accent ring-1 ring-bf-accent/25 shadow-sm shadow-bf-accent/10"
                  : "text-bf-muted hover:bg-white/[0.04] hover:text-bf-text"
              }`
            }
          >
            {({ isActive }) => (
              <>
                {isActive && (
                  <span className="absolute left-0 top-1/2 h-5 w-0.5 -translate-y-1/2 rounded-r-full bg-gradient-to-b from-bf-accent to-bf-cyan" />
                )}
                <Icon className="h-[18px] w-[18px] shrink-0 transition duration-200 group-hover:scale-105" />
                <span>{label}</span>
              </>
            )}
          </NavLink>
        ))}
      </nav>

      <div className="space-y-2.5 border-t border-white/[0.07] p-4">
        <div className="rounded-xl border border-white/[0.08] bg-[#060C16]/80 p-3 backdrop-blur">
          <div className="flex items-center gap-2.5 text-xs font-medium">
            <span
              className={`bf-pulse-node h-2.5 w-2.5 rounded-full ${
                backendOnline ? "bg-bf-accent text-bf-accent" : "bg-bf-danger text-bf-danger"
              }`}
            />
            <span className="text-bf-text">
              {backendOnline ? "Gateway Online" : "Gateway Offline"}
            </span>
          </div>
          <p className="mt-1.5 text-[11px] text-bf-muted">
            {mode === "demo" ? "Isolated mock mode active" : "Live provider mode active"}
          </p>
          {settings && (
            <p className="mt-1 text-[10px] font-mono text-bf-muted/80">
              Est. rate: ₹{settings.usd_to_inr_rate}/USD
            </p>
          )}
        </div>
        <a
          href="https://github.com/aaditya125/budgetflow-ai"
          target="_blank"
          rel="noreferrer"
          className="block text-center text-[11px] text-bf-muted/75 transition hover:text-bf-accent"
        >
          Built by <span className="font-semibold text-bf-text">aaditya125</span> · MIT
        </a>
      </div>
    </div>
  );

  return (
    <div className="bf-canvas flex min-h-screen text-bf-text">
      {/* Ambient background graphics */}
      <div className="bf-grid-overlay" aria-hidden="true" />
      <div
        className="bf-aurora-orb left-[-120px] top-[-100px] h-[360px] w-[360px] bg-[#00DFA2]/12"
        aria-hidden="true"
      />
      <div
        className="bf-aurora-orb bottom-[-140px] right-[-100px] h-[420px] w-[420px] bg-[#6366F1]/14"
        style={{ animationDelay: "-6s" }}
        aria-hidden="true"
      />

      {/* Desktop persistent sidebar */}
      <aside className="hidden w-64 shrink-0 border-r border-white/[0.07] lg:fixed lg:inset-y-0 lg:z-40 lg:block">
        {sidebarContent}
      </aside>

      {/* Mobile slide-over drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-black/70 backdrop-blur-sm"
            onClick={() => setMobileOpen(false)}
          />
          <aside className="relative z-10 h-full w-72 max-w-[82vw] border-r border-white/[0.08] shadow-2xl">
            {sidebarContent}
          </aside>
        </div>
      )}

      {/* Main area */}
      <div className="relative z-10 flex min-w-0 flex-1 flex-col lg:pl-64">
        <header className="sticky top-0 z-30 flex flex-wrap items-center justify-between gap-3 border-b border-white/[0.07] bg-[#060B14]/75 px-4 py-3 backdrop-blur-xl md:px-6">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              className="rounded-xl border border-white/[0.1] bg-bf-card/80 p-2 text-bf-text lg:hidden"
              aria-label="Open navigation"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="flex items-center gap-2.5">
              <span className="font-display text-sm font-bold tracking-tight text-bf-text md:text-base">
                BudgetFlow <span className="text-bf-accent">AI</span>
              </span>
              <span
                className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-semibold ${
                  mode === "demo"
                    ? "border-amber-400/35 bg-amber-400/10 text-amber-300"
                    : "border-bf-accent/35 bg-bf-accent/10 text-bf-accent"
                }`}
              >
                <span
                  className={`h-1.5 w-1.5 rounded-full ${
                    mode === "demo" ? "bg-amber-400" : "bg-bf-accent"
                  }`}
                />
                {mode === "demo" ? "Demo Mode" : "Live Mode"}
              </span>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {/* Mode toggle */}
            <div className="flex rounded-xl border border-white/[0.08] bg-bf-sidebar/90 p-0.5 text-xs">
              <button
                type="button"
                onClick={() => void setMode("demo")}
                className={`rounded-lg px-2.5 py-1.5 font-medium transition ${
                  mode === "demo"
                    ? "bg-amber-400/20 text-amber-200 shadow-sm"
                    : "text-bf-muted hover:text-bf-text"
                }`}
              >
                Demo
              </button>
              <button
                type="button"
                onClick={() => void setMode("real")}
                className={`rounded-lg px-2.5 py-1.5 font-medium transition ${
                  mode === "real"
                    ? "bg-bf-accent/20 text-bf-accent shadow-sm"
                    : "text-bf-muted hover:text-bf-text"
                }`}
              >
                Real
              </button>
            </div>

            {/* Currency toggle */}
            <div className="flex rounded-xl border border-white/[0.08] bg-bf-sidebar/90 p-0.5 text-xs">
              <button
                type="button"
                onClick={() => void setCurrency("INR")}
                className={`rounded-lg px-2.5 py-1.5 font-medium transition ${
                  currency === "INR"
                    ? "bg-bf-accent/20 text-bf-accent shadow-sm"
                    : "text-bf-muted hover:text-bf-text"
                }`}
              >
                INR (₹)
              </button>
              <button
                type="button"
                onClick={() => void setCurrency("USD")}
                className={`rounded-lg px-2.5 py-1.5 font-medium transition ${
                  currency === "USD"
                    ? "bg-bf-accent/20 text-bf-accent shadow-sm"
                    : "text-bf-muted hover:text-bf-text"
                }`}
              >
                USD ($)
              </button>
            </div>
          </div>
        </header>

        {mode === "demo" && (
          <div className="flex items-center gap-2 border-b border-amber-500/20 bg-amber-500/[0.06] px-4 py-2 text-xs text-amber-200/90 backdrop-blur md:px-6">
            <ShieldAlert className="h-4 w-4 shrink-0 text-amber-400" />
            <span>
              <strong>Simulated Demo Data:</strong> Viewing synthetic metrics and deterministic mock
              responses. No paid API keys required and real-mode records are kept separate.
            </span>
          </div>
        )}

        <main className="mx-auto w-full max-w-[1440px] flex-1 p-4 md:p-6">
          <div key={location.pathname} className="bf-page-enter">
            <Outlet />
          </div>
        </main>
      </div>
    </div>
  );
};
