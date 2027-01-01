import React from "react";
import type { LucideIcon } from "lucide-react";

interface KpiCardProps {
  title: string;
  value: string;
  subtitle?: string;
  icon: LucideIcon;
  accent?: "emerald" | "blue" | "amber" | "purple";
  badge?: string;
  className?: string;
}

const ACCENT_MAP = {
  emerald: "bg-gradient-to-br from-[#00DFA2]/25 to-[#22D3EE]/15 text-bf-accent border-bf-accent/30",
  blue: "bg-gradient-to-br from-blue-500/25 to-cyan-500/15 text-cyan-300 border-cyan-400/30",
  amber: "bg-gradient-to-br from-amber-500/25 to-orange-500/15 text-amber-300 border-amber-400/30",
  purple: "bg-gradient-to-br from-indigo-500/25 to-purple-500/15 text-indigo-300 border-indigo-400/30",
};

const TOP_LINE_MAP = {
  emerald: "from-[#00DFA2] via-[#22D3EE] to-transparent",
  blue: "from-cyan-400 via-blue-500 to-transparent",
  amber: "from-amber-400 via-orange-500 to-transparent",
  purple: "from-indigo-400 via-purple-500 to-transparent",
};

export const KpiCard: React.FC<KpiCardProps> = ({
  title,
  value,
  subtitle,
  icon: Icon,
  accent = "emerald",
  badge,
  className = "",
}) => (
  <div className={`bf-card-interactive group flex flex-col justify-between p-5 ${className}`}>
    <div
      className={`pointer-events-none absolute inset-x-0 top-0 h-[2px] bg-gradient-to-r opacity-70 transition-opacity duration-300 group-hover:opacity-100 ${TOP_LINE_MAP[accent]}`}
    />
    <div className="flex items-start justify-between gap-3">
      <div>
        <p className="text-[11px] font-semibold uppercase tracking-[0.12em] text-bf-muted">{title}</p>
        <p className="mt-2.5 font-display text-2xl font-bold tracking-tight text-bf-text lg:text-[29px]">
          {value}
        </p>
      </div>
      <div
        className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border transition duration-300 group-hover:scale-110 ${ACCENT_MAP[accent]}`}
      >
        <Icon className="h-5 w-5" />
      </div>
    </div>
    {(subtitle || badge) && (
      <div className="mt-3 flex items-center justify-between gap-2 text-xs text-bf-muted">
        <span className="truncate">{subtitle}</span>
        {badge && (
          <span className="shrink-0 whitespace-nowrap rounded-md border border-white/[0.06] bg-bf-bg/80 px-2 py-0.5 text-[10px] font-medium text-bf-muted">
            {badge}
          </span>
        )}
      </div>
    )}
  </div>
);
